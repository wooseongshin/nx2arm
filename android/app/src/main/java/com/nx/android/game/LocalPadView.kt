package com.nx.android.game

import android.content.Context
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.Paint
import android.graphics.RectF
import android.view.View
import kotlin.math.min

/**
 * Lightweight controller-only surface for HDMI mode. The same native geometry
 * is used by hit testing, so controls stay aligned with the selected layout.
 * It is non-clickable: GameActivity's existing packed touch path owns input.
 */
internal class LocalPadView(context: Context) : View(context) {
    private val controls = arrayOf("L", "R", "", "A", "B", "X", "Y", "L", "ZL", "R", "ZR", "−", "+", "L3", "R3", "Menu")
    private val values = FloatArray(6 + controls.size * 9)
    private val paint = Paint(Paint.ANTI_ALIAS_FLAG).apply { textAlign = Paint.Align.CENTER }
    private val bounds = RectF()
    private val bg = Color.rgb(15, 18, 22)
    private val idle = Color.rgb(45, 61, 75)
    private val held = Color.rgb(113, 180, 192)
    private val ink = Color.rgb(238, 245, 248)

    init { isClickable = false; isFocusable = false }

    override fun onDraw(canvas: Canvas) {
        canvas.drawColor(bg)
        if (!Native.overlayPacked(width, height, values)) return
        val visibility = values[4 + controls.size * 9].toInt()
        for (i in controls.indices) {
            if (visibility == 0 || (visibility != 1 && i != controls.lastIndex)) continue
            val b = 4 + 9 * i
            if (values[b] < 0) continue
            val x = values[b + 1]; val y = values[b + 2]
            val w = values[b + 3]; val h = values[b + 4]
            if (w <= 0 || h <= 0) continue
            bounds.set(x - w, y - h, x + w, y + h)
            paint.color = if (values[b + 5] != 0f) held else idle
            if (i <= 1) {
                canvas.drawOval(bounds, paint)
                paint.color = held
                val travel = min(w, h) * .45f
                canvas.drawCircle(x + values[b + 6] * travel, y + values[b + 7] * travel, min(w, h) * .44f, paint)
            } else {
                canvas.drawRoundRect(bounds, min(w, h) * .44f, min(w, h) * .44f, paint)
                paint.color = ink; paint.textSize = min(w, h) * .75f
                if (i == 2) {
                    canvas.drawText("▲", x, y - h * .45f, paint)
                    canvas.drawText("▼", x, y + h * .75f, paint)
                    canvas.drawText("◀", x - w * .55f, y + h * .12f, paint)
                    canvas.drawText("▶", x + w * .55f, y + h * .12f, paint)
                } else canvas.drawText(controls[i], x, y - (paint.ascent() + paint.descent()) / 2f, paint)
            }
        }
        // Touch events invalidate immediately; lazy refresh covers settings/menu/layout changes.
        if (isShown) postInvalidateDelayed(250)
    }
}
