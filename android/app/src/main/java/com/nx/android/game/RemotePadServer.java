package com.nx.android.game;

import java.io.*;
import javax.net.ssl.*;
import java.security.KeyStore;
import java.security.GeneralSecurityException;
import java.net.*;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.SecureRandom;
import java.util.Base64;
import java.util.HashMap;
import java.util.Locale;
import java.util.Map;

/** Local, one-player WebSocket receiver. No Android dependencies, no game/UI work on this thread. */
public final class RemotePadServer implements Closeable {
    public interface Sink {
        boolean apply(boolean connected, int buttons, int lx, int ly, int rx, int ry);
    }

    private static final int WATCHDOG_MS = 750;
    private static final int MAX_HEADER_BYTES = 8192;
    private static final String WS_GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11";
    private final ServerSocket listener;
    private final byte[] page;
    private final Sink sink;
    private final Motion motion;
    private final String scheme;
    public interface Motion {
        void sample(boolean reset, int x, int y, int z, int gx, int gy, int gz);
    }

    public static SSLContext identity(InputStream file, char[] password) throws IOException, GeneralSecurityException {
        KeyStore store = KeyStore.getInstance("PKCS12");
        store.load(file, password);
        java.util.Enumeration<String> names = store.aliases();
        boolean key = false;
        while (names.hasMoreElements()) if (store.isKeyEntry(names.nextElement())) key = true;
        if (!key) throw new IOException("No server private key");
        KeyManagerFactory km = KeyManagerFactory.getInstance(KeyManagerFactory.getDefaultAlgorithm());
        km.init(store, password);
        SSLContext tls = SSLContext.getInstance("TLS");
        tls.init(km.getKeyManagers(), null, null);
        return tls;
    }
    private final String authority, path;
    private Socket current;
    private boolean closed, claimed;

    /** Bind only the address selected by the user-facing LAN setup (never wildcard). */
    public static RemotePadServer open(InetAddress address, byte[] page, Sink sink) throws IOException {
        return open(address, page, sink, null, null);
    }

    public static RemotePadServer open(InetAddress address, byte[] page, Sink sink,
            Motion motion, SSLContext tls) throws IOException {
        if (!(address instanceof Inet4Address) || address.isAnyLocalAddress() || address.isMulticastAddress())
            throw new IOException("Select an IPv4 LAN address");
        ServerSocket listener = tls == null ? new ServerSocket() : tls.getServerSocketFactory().createServerSocket();
        try {
            listener.bind(new InetSocketAddress(address, 0), 2);
            RemotePadServer server = new RemotePadServer(listener, page, sink, motion);
            Thread worker = new Thread(server::run, "nx2a LAN pad");
            worker.setDaemon(true);
            worker.start();
            return server;
        } catch (IOException | RuntimeException e) {
            listener.close();
            throw e;
        }
    }

    private RemotePadServer(ServerSocket listener, byte[] page, Sink sink, Motion motion) {
        this.listener = listener;
        this.page = page;
        this.sink = sink;
        this.motion = motion;
        scheme = listener instanceof SSLServerSocket ? "https://" : "http://";
        authority = listener.getInetAddress().getHostAddress() + ":" + listener.getLocalPort();
        byte[] random = new byte[16];
        new SecureRandom().nextBytes(random);
        StringBuilder token = new StringBuilder("/");
        for (byte b : random) token.append(String.format(Locale.ROOT, "%02x", b & 255));
        path = token.toString();
    }

    public String url() { return scheme + authority + path; }

    private synchronized boolean attach(Socket socket) {
        if (closed) return false;
        current = socket;
        return true;
    }

    private synchronized boolean publish(int buttons, int lx, int ly, int rx, int ry) {
        if (closed) return false;
        boolean accepted = sink.apply(true, buttons, lx, ly, rx, ry);
        if (accepted) claimed = true; else release();
        return accepted;
    }

    private synchronized boolean sample(byte[] payload) {
        if (closed || !claimed || motion == null || !(listener instanceof SSLServerSocket)) return false;
        int mode = payload[0] & 255;
        if (mode > 1) return false;
        motion.sample(mode == 0, stick(payload,1), stick(payload,3), stick(payload,5),
                stick(payload,7), stick(payload,9), stick(payload,11));
        return true;
    }

    private synchronized void release() {
        if (claimed) {
            claimed = false;
            sink.apply(false, 0, 0, 0, 0, 0);
        }
    }

    @Override public synchronized void close() {
        if (closed) return;
        closed = true;
        release();
        try { listener.close(); } catch (IOException ignored) {}
        if (current != null) try { current.close(); } catch (IOException ignored) {}
    }

    private void run() {
        while (!listener.isClosed()) {
            try (Socket socket = listener.accept()) {
                if (!attach(socket)) return;
                socket.setSoTimeout(WATCHDOG_MS);
                socket.setTcpNoDelay(true);
                try { serve(socket); } finally { release(); }
            } catch (IOException | RuntimeException ignored) {
                // A dropped/invalid connection is a normal release, never an input hold.
            } finally {
                synchronized (this) { current = null; }
            }
        }
    }

    private static void write(OutputStream out, String s) throws IOException {
        out.write(s.getBytes(StandardCharsets.US_ASCII));
    }

    private void response(OutputStream out, String status, String type, byte[] body) throws IOException {
        write(out, "HTTP/1.1 " + status + "\r\nConnection: close\r\nContent-Type: " + type
                + "\r\nContent-Length: " + body.length + "\r\nCache-Control: no-store\r\n"
                + "X-Content-Type-Options: nosniff\r\nReferrer-Policy: no-referrer\r\n"
                + "Content-Security-Policy: default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self' " + (listener instanceof SSLServerSocket ? "wss://" : "ws://") + authority + "; frame-ancestors 'none'\r\n\r\n");
        out.write(body);
        out.flush();
    }

    private void serve(Socket socket) throws IOException {
        DataInputStream in = new DataInputStream(new BufferedInputStream(socket.getInputStream(), 2048));
        OutputStream out = socket.getOutputStream();
        // Bound headers without BufferedReader's unbounded readLine.
        ByteArrayOutputStream header = new ByteArrayOutputStream(1024);
        int end = 0;
        while (header.size() < MAX_HEADER_BYTES && end != 0x0d0a0d0a) {
            int b = in.readUnsignedByte();
            header.write(b);
            end = (end << 8) | b;
        }
        if (end != 0x0d0a0d0a) return;
        String[] lines = new String(header.toByteArray(), StandardCharsets.US_ASCII).split("\r\n");
        String[] request = lines[0].split(" ");
        Map<String,String> headers = new HashMap<>();
        for (int i = 1; i < lines.length; i++) {
            int colon = lines[i].indexOf(':');
            if (colon <= 0) return;
            String name = lines[i].substring(0, colon).toLowerCase(Locale.ROOT);
            if (headers.put(name, lines[i].substring(colon + 1).trim()) != null) return;
        }
        if (request.length != 3 || !"GET".equals(request[0]) || !"HTTP/1.1".equals(request[2])
                || !authority.equals(headers.get("host"))) {
            response(out, "400 Bad Request", "text/plain", new byte[0]); return;
        }
        if (path.equals(request[1])) {
            response(out, "200 OK", "text/html; charset=utf-8", page); return;
        }
        if (!(path + "/ws").equals(request[1])) {
            response(out, "404 Not Found", "text/plain", new byte[0]); return;
        }
        String key = headers.get("sec-websocket-key");
        String connection = headers.getOrDefault("connection", "").toLowerCase(Locale.ROOT);
        if (!(scheme + authority).equals(headers.get("origin"))
                || !"websocket".equalsIgnoreCase(headers.get("upgrade"))
                || !connection.contains("upgrade") || !"13".equals(headers.get("sec-websocket-version"))
                || key == null || !validKey(key)) {
            response(out, "403 Forbidden", "text/plain", new byte[0]); return;
        }
        if (!publish(0, 0, 0, 0, 0)) {
            response(out, "409 Conflict", "text/plain", new byte[0]); return;
        }
        String accept;
        try {
            accept = Base64.getEncoder().encodeToString(MessageDigest.getInstance("SHA-1")
                    .digest((key + WS_GUID).getBytes(StandardCharsets.US_ASCII)));
        } catch (java.security.NoSuchAlgorithmException e) { throw new IOException(e); }
        write(out, "HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                + "Sec-WebSocket-Accept: " + accept + "\r\n\r\n");
        out.flush();
        frames(socket, in, out);
    }

    private static boolean validKey(String key) {
        try { return Base64.getDecoder().decode(key).length == 16; }
        catch (IllegalArgumentException ignored) { return false; }
    }

    private void frames(Socket socket, DataInputStream in, OutputStream out) throws IOException {
        byte[] payload = new byte[125], mask = new byte[4];
        long last = System.nanoTime();
        for (;;) {
            long remaining = WATCHDOG_MS - (System.nanoTime() - last) / 1000000L;
            if (remaining <= 0) return;
            socket.setSoTimeout((int)remaining);
            int first = in.readUnsignedByte(), second = in.readUnsignedByte();
            int opcode = first & 15, length = second & 127;
            // Only FIN, masked packets. No extensions, fragmentation or extended lengths.
            if ((first & 0xf0) != 0x80 || (second & 0x80) == 0 || length > 125) return;
            if ((opcode == 2 && length != 10 && length != 13) || (opcode != 2 && opcode != 8 && opcode != 9 && opcode != 10)) return;
            in.readFully(mask);
            in.readFully(payload, 0, length);
            for (int i = 0; i < length; i++) payload[i] ^= mask[i & 3];
            if (System.nanoTime() - last >= WATCHDOG_MS * 1000000L) return;
            if (opcode == 8) { out.write(0x88); out.write(0); out.flush(); return; }
            if (opcode == 9) { out.write(0x8a); out.write(length); out.write(payload, 0, length); out.flush(); continue; }
            if (opcode == 10) continue;
            // Only pad snapshots renew the watchdog, even during continuous motion.
            if (length == 13) { if (!sample(payload)) return; continue; }
            // 10 bytes: little-endian button bitmask, four signed 16-bit stick axes (Y positive up).
            if (!publish(u16(payload, 0), stick(payload, 2), stick(payload, 4), stick(payload, 6), stick(payload, 8))) return;
            last = System.nanoTime();
        }
    }

    private static int u16(byte[] bytes, int i) { return (bytes[i] & 255) | ((bytes[i+1] & 255) << 8); }
    private static int stick(byte[] bytes, int i) { return Math.max(-32767, (short)u16(bytes, i)); }
}
