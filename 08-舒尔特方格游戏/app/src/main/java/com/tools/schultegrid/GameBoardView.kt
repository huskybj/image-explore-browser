package com.tools.schultegrid

import android.content.Context
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.Paint
import android.graphics.Path
import android.graphics.PointF
import android.graphics.Typeface
import android.os.Handler
import android.os.Looper
import android.os.SystemClock
import android.util.AttributeSet
import android.view.MotionEvent
import android.view.View
import java.util.Random
import kotlin.math.min

/**
 * 舒尔特方格游戏画布：正方形区域，内部 N 个大小不一的多边形，
 * 全部严丝合缝铺满，每格随机写 1~N，按 1→N 顺序点击，计时并记录错误。
 * 暂停时画深色遮罩盖住游戏画面，仅保留"已暂停"提示。
 */
class GameBoardView @JvmOverloads constructor(
    context: Context, attrs: AttributeSet? = null
) : View(context, attrs) {

    data class Tile(
        val number: Int,
        val shape: List<PointF>,
        val center: PointF,
        val fontSize: Float,
        var done: Boolean = false,
        var wrongUntil: Long = 0L
    )

    var tiles: List<Tile> = emptyList()
        private set
    private var nextExpected = 1
    private var mistakes = 0
    private var startTime = 0L
    private var elapsedMs = 0L
    private var running = false
    private var paused = false
    private var finished = false

    private var onProgress: ((next: Int, total: Int, elapsedMs: Long, mistakes: Int) -> Unit)? = null
    private var onFinish: ((elapsedMs: Long, mistakes: Int, total: Int) -> Unit)? = null

    private val fillDone = Paint(Paint.ANTI_ALIAS_FLAG).apply { color = Color.parseColor("#57C98B") }
    private val fillTodo = Paint(Paint.ANTI_ALIAS_FLAG).apply { color = Color.parseColor("#FFFFFF") }
    private val fillWrong = Paint(Paint.ANTI_ALIAS_FLAG).apply { color = Color.parseColor("#FF8A80") }
    private val fillAlt = Paint(Paint.ANTI_ALIAS_FLAG).apply { color = Color.parseColor("#EEF3FF") }
    private val borderPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        style = Paint.Style.STROKE; color = Color.parseColor("#B9C6DC"); strokeWidth = 2f
    }
    private val numberPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        color = Color.parseColor("#26324A"); textAlign = Paint.Align.CENTER
    }
    private val numberDonePaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        color = Color.WHITE; textAlign = Paint.Align.CENTER
    }

    // 暂停遮罩
    private val maskPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply { color = Color.parseColor("#E61A2233") }
    private val maskTitlePaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        color = Color.WHITE; textAlign = Paint.Align.CENTER
        typeface = Typeface.DEFAULT_BOLD
    }
    private val maskHintPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        color = Color.parseColor("#CFD8EA"); textAlign = Paint.Align.CENTER
    }

    private val handler = Handler(Looper.getMainLooper())
    private val ticker = object : Runnable {
        override fun run() {
            if (running && !paused && !finished) {
                elapsedMs = SystemClock.elapsedRealtime() - startTime
                onProgress?.invoke(nextExpected, tiles.size, elapsedMs, mistakes)
                handler.postDelayed(this, 50)
            }
        }
    }

    /** 开始新一局：count 块，sizeVar 大小差异，shapeVar 形状多样度 */
    fun newGame(
        count: Int, sizeVar: Float, shapeVar: Float,
        seed: Long = System.currentTimeMillis()
    ) {
        val size = 1000f
        val rng = Random(seed)
        val polys = Geometry.randomSplitCells(count, sizeVar, shapeVar, size, rng)
        val numbers = (1..count).toMutableList().also { it.shuffle(kotlin.random.Random(seed + 7)) }
        tiles = polys.mapIndexed { i, poly ->
            val c = Geometry.centroid(poly)
            val inr = Geometry.inscribedRadius(poly, c)
            // 数字字号按块的内切半径自适应：大块大字，小块小字
            val fs = (inr * 1.15f).coerceIn(16f, 130f)
            Tile(numbers[i], poly, c, fs)
        }
        nextExpected = 1
        mistakes = 0
        elapsedMs = 0L
        finished = false
        paused = false
        running = true
        startTime = SystemClock.elapsedRealtime()
        handler.removeCallbacks(ticker)
        handler.post(ticker)
        invalidate()
    }

    fun setCallbacks(
        onProgress: (next: Int, total: Int, elapsedMs: Long, mistakes: Int) -> Unit,
        onFinish: (elapsedMs: Long, mistakes: Int, total: Int) -> Unit
    ) {
        this.onProgress = onProgress
        this.onFinish = onFinish
    }

    fun pause() {
        if (running && !finished && !paused) {
            paused = true
            elapsedMs = SystemClock.elapsedRealtime() - startTime
            handler.removeCallbacks(ticker)
            onProgress?.invoke(nextExpected, tiles.size, elapsedMs, mistakes)
            invalidate()
        }
    }

    fun resume() {
        if (!paused || finished) return
        paused = false
        startTime = SystemClock.elapsedRealtime() - elapsedMs
        handler.post(ticker)
        invalidate()
    }

    fun isPaused() = paused
    fun isFinished() = finished

    /** 保持正方形 */
    override fun onMeasure(widthSpec: Int, heightSpec: Int) {
        val w = MeasureSpec.getSize(widthSpec)
        val h = MeasureSpec.getSize(heightSpec)
        val s = min(w, h)
        setMeasuredDimension(s, s)
    }

    override fun onDraw(canvas: Canvas) {
        super.onDraw(canvas)
        if (tiles.isEmpty()) return
        canvas.save()
        canvas.scale(width / 1000f, height / 1000f)

        val now = SystemClock.elapsedRealtime()
        for ((idx, tile) in tiles.withIndex()) {
            val path = Path()
            tile.shape.forEachIndexed { i, p ->
                if (i == 0) path.moveTo(p.x, p.y) else path.lineTo(p.x, p.y)
            }
            path.close()

            val wrong = now < tile.wrongUntil
            val paint = when {
                wrong -> fillWrong
                tile.done -> fillDone
                idx % 2 == 1 -> fillAlt   // 相邻块淡蓝/白交替，方便看清边界
                else -> fillTodo
            }
            canvas.drawPath(path, paint)
            canvas.drawPath(path, borderPaint)

            val text = tile.number.toString()
            val tp = if (tile.done && !wrong) numberDonePaint else numberPaint
            // 每位数字用该块自适应字号，两位数略缩以免挤
            val fs = if (text.length >= 2) tile.fontSize * 0.82f else tile.fontSize
            tp.textSize = fs
            val metrics = tp.fontMetrics
            canvas.drawText(text, tile.center.x, tile.center.y - (metrics.ascent + metrics.descent) / 2f, tp)
        }
        canvas.restore()

        if (paused) drawPauseMask(canvas)
    }

    /** 暂停：深色遮罩盖住整个游戏画面，写提示 */
    private fun drawPauseMask(canvas: Canvas) {
        val w = width.toFloat()
        val h = height.toFloat()
        canvas.drawRect(0f, 0f, w, h, maskPaint)
        val titleSize = (w * 0.085f).coerceIn(22f, 56f)
        val hintSize = (w * 0.042f).coerceIn(13f, 26f)
        maskTitlePaint.textSize = titleSize
        maskHintPaint.textSize = hintSize
        val cy = h / 2f
        canvas.drawText("已 暂 停", w / 2f, cy - titleSize * 0.15f, maskTitlePaint)
        canvas.drawText("点击下方「继续」恢复", w / 2f, cy + titleSize * 1.15f, maskHintPaint)
    }

    override fun onTouchEvent(event: MotionEvent): Boolean {
        // 暂停时遮罩拦截一切触摸，不响应游戏点击
        if (!running || paused || finished || event.action != MotionEvent.ACTION_UP) return true
        val lx = event.x / width * 1000f
        val ly = event.y / height * 1000f
        val hit = tiles.find { Geometry.pointInPolygon(lx, ly, it.shape) } ?: return true

        if (hit.number == nextExpected) {
            hit.done = true
            nextExpected++
            if (nextExpected > tiles.size) {
                finished = true
                running = false
                handler.removeCallbacks(ticker)
                elapsedMs = SystemClock.elapsedRealtime() - startTime
                onProgress?.invoke(nextExpected - 1, tiles.size, elapsedMs, mistakes)
                onFinish?.invoke(elapsedMs, mistakes, tiles.size)
            }
        } else {
            mistakes++
            hit.wrongUntil = SystemClock.elapsedRealtime() + 400L
        }
        invalidate()
        return true
    }
}
