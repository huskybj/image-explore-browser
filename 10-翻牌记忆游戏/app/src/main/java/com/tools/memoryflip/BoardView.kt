package com.tools.memoryflip

import android.animation.ValueAnimator
import android.content.Context
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.Paint
import android.graphics.RectF
import android.util.AttributeSet
import android.view.MotionEvent
import android.view.View
import android.view.animation.LinearInterpolator
import kotlin.math.min

/**
 * 棋盘自绘 View：绘制牌背/牌面/翻开动画，处理点击。
 */
class BoardView @JvmOverloads constructor(
    context: Context, attrs: AttributeSet? = null
) : View(context, attrs) {

    var logic: GameLogic? = null
    var onFlipResult: ((Int) -> Unit)? = null   // 把 flip 结果回调给 Activity

    private val cardPaint = Paint(Paint.ANTI_ALIAS_FLAG)
    private val backPaint = Paint(Paint.ANTI_ALIAS_FLAG)
    private val goldPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        color = Color.parseColor("#FFCA28"); style = Paint.Style.STROKE; strokeWidth = 3f
    }
    // 每张牌翻开进度 0(背面)~1(正面)
    private var reveal = floatArrayOf()

    fun bindGame(g: GameLogic) {
        logic = g
        reveal = FloatArray(g.total)
        // 已配对/中心牌默认显示正面
        for (i in 0 until g.total) if (g.matched[i] || i == g.centerIndex) reveal[i] = 1f
        invalidate()
    }

    /** 播放翻开动画；pos 为格子下标 */
    fun animateReveal(pos: Int, showFace: Boolean) {
        val target = if (showFace) 1f else 0f
        val from = reveal[pos]
        if (from == target) return
        val anim = ValueAnimator.ofFloat(from, target).apply {
            duration = 220
            interpolator = LinearInterpolator()
            addUpdateListener {
                reveal[pos] = it.animatedValue as Float
                invalidate()
            }
        }
        anim.start()
    }

    /** 牌面尺寸发生变化（新一局）时重置动画数组 */
    private fun ensureReveal() {
        val g = logic ?: return
        if (reveal.size != g.total) {
            reveal = FloatArray(g.total)
            for (i in 0 until g.total) if (g.matched[i] || i == g.centerIndex) reveal[i] = 1f
        }
    }

    override fun onDraw(canvas: Canvas) {
        super.onDraw(canvas)
        val g = logic ?: return
        ensureReveal()
        val n = g.n
        val pad = 6f
        val cell = min(width, height).toFloat() / n
        val s = cell - pad * 2
        for (i in 0 until g.total) {
            val r = i / n; val c = i % n
            val x = c * cell + pad; val y = r * cell + pad
            drawCard(canvas, g, i, x, y, s)
        }
    }

    private fun drawCard(canvas: Canvas, g: GameLogic, i: Int, x: Float, y: Float, s: Float) {
        val rv = reveal[i]
        // 牌背（蓝底 + 白边 + 中心问号/花纹）
        if (rv < 1f) {
            backPaint.color = Color.parseColor("#1E88E5")
            canvas.drawRoundRect(RectF(x, y, x + s, y + s), 10f, 10f, backPaint)
            backPaint.color = Color.parseColor("#BBDEFB")
            backPaint.style = Paint.Style.STROKE
            backPaint.strokeWidth = 3f
            canvas.drawRoundRect(RectF(x + 5, y + 5, x + s - 5, y + s - 5), 8f, 8f, backPaint)
            backPaint.style = Paint.Style.FILL
            if (rv < 0.5f) {
                backPaint.color = Color.WHITE
                backPaint.textAlign = Paint.Align.CENTER
                backPaint.textSize = s * 0.42f
                backPaint.isFakeBoldText = true
                val fm = backPaint.fontMetrics
                canvas.drawText("?", x + s / 2, y + s / 2 - (fm.ascent + fm.descent) / 2, backPaint)
            }
        }
        // 牌面（正面，随 reveal 缩放露出）
        if (rv > 0f) {
            val scale = 0.6f + 0.4f * rv   // 轻微放大进场
            val inset = s * (1 - scale) / 2
            val fx = x + inset; val fy = y + inset; val fs = s * scale
            cardPaint.color = if (g.matched[i]) Color.parseColor("#E8F5E9") else Color.WHITE
            canvas.drawRoundRect(RectF(fx, fy, fx + fs, fy + fs), 10f, 10f, cardPaint)
            if (g.faces[i] == GameLogic.CENTER_FACE) {
                // 中心主题牌：橙底★ + "主题"
                cardPaint.color = Color.parseColor("#FFF3E0")
                canvas.drawRoundRect(RectF(fx, fy, fx + fs, fy + fs), 10f, 10f, cardPaint)
                goldPaint.color = Color.parseColor("#FF7043")
                canvas.drawRoundRect(RectF(fx + 2, fy + 2, fx + fs - 2, fy + fs - 2), 10f, 10f, goldPaint)
                drawStarShape(canvas, fx + fs / 2, fy + fs / 2 - fs * 0.05f, fs * 0.26f)
                cardPaint.color = Color.parseColor("#E65100")
                cardPaint.textAlign = Paint.Align.CENTER
                cardPaint.textSize = fs * 0.15f
                canvas.drawText("主题", fx + fs / 2, fy + fs * 0.88f, cardPaint)
            } else {
                CardArt.drawFace(canvas, g.faces[i], fx + fs * 0.04f, fy + fs * 0.04f, fs * 0.92f)
            }
            // 配对成功绿框
            if (g.matched[i]) {
                cardPaint.color = Color.parseColor("#43A047")
                cardPaint.style = Paint.Style.STROKE
                cardPaint.strokeWidth = 4f
                canvas.drawRoundRect(RectF(fx + 2, fy + 2, fx + fs - 2, fy + fs - 2), 10f, 10f, cardPaint)
                cardPaint.style = Paint.Style.FILL
            }
        }
    }

    private fun drawStarShape(canvas: Canvas, cx: Float, cy: Float, r: Float) {
        val p = android.graphics.Path()
        val ri = r * 0.45f
        for (k in 0..9) {
            val rad = if (k % 2 == 0) r else ri
            val a = (k * Math.PI / 5 - Math.PI / 2)
            val px = cx + rad * Math.cos(a).toFloat()
            val py = cy + rad * Math.sin(a).toFloat()
            if (k == 0) p.moveTo(px, py) else p.lineTo(px, py)
        }
        p.close()
        cardPaint.color = Color.parseColor("#FFA000")
        canvas.drawPath(p, cardPaint)
    }

    override fun onTouchEvent(event: MotionEvent): Boolean {
        if (event.action != MotionEvent.ACTION_UP) return true
        val g = logic ?: return true
        val n = g.n
        val cell = min(width, height).toFloat() / n
        val c = (event.x / cell).toInt()
        val r = (event.y / cell).toInt()
        if (r < 0 || r >= n || c < 0 || c >= n) return true
        val pos = r * n + c
        if (pos == g.centerIndex || g.matched[pos] || g.flipped[pos]) return true

        val result = g.flip(pos)
        animateReveal(pos, true)
        // 配对失败：延迟盖回那两张
        if (result == 4) {
            val pair = g.lastMismatchPair
            if (pair != null) {
                postDelayed({
                    g.hideBack(pair.first, pair.second)
                    animateReveal(pair.first, false)
                    animateReveal(pair.second, false)
                }, 800)
            }
        }
        onFlipResult?.invoke(result)
        invalidate()
        return true
    }
}
