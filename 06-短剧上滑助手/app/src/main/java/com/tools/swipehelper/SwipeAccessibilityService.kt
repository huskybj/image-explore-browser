package com.tools.swipehelper

import android.accessibilityservice.AccessibilityService
import android.accessibilityservice.GestureDescription
import android.content.Context
import android.content.Intent
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.Paint
import android.graphics.Path
import android.graphics.PixelFormat
import android.os.Build
import android.os.Handler
import android.os.Looper
import android.os.VibrationEffect
import android.os.Vibrator
import android.util.Log
import android.view.Gravity
import android.view.MotionEvent
import android.view.View
import android.view.WindowManager
import android.view.accessibility.AccessibilityEvent
import android.view.accessibility.AccessibilityNodeInfo
import kotlin.math.abs
import kotlin.random.Random

/**
 * 上滑助手核心服务。
 *
 * 功能：
 *  1. 手动：用户点击悬浮球 → 模拟一次上滑手势（兜底）。
 *  2. 自动：当屏幕上出现用户设定的提示文字（默认「上滑继续观看短剧」）时，
 *     自动模拟一次上滑手势，带冷却时间防止连续触发。
 *
 * 边界：
 *  - 只读取屏幕上可见的文字用于关键词匹配，不上传、不存储、不识别其他内容。
 *  - 不拦截、不修改任何第三方 App 的数据与页面，广告照常完整播放。
 *  - 一切行为限于用户本机，作者不用于商业用途、不对外分发牟利。
 *
 * v1.4 修复：自动触发逻辑回退到 v1.1 的稳定形态（识别时即置冷却、去掉排队锁），
 * 并全面埋入本机日志，方便定位"为什么没滑"。
 */
class SwipeAccessibilityService : AccessibilityService() {

    companion object {
        private const val TAG = "SwipeHelper"
        var instance: SwipeAccessibilityService? = null
            private set
        const val DEFAULT_KEYWORD = "上滑继续观看短剧"
    }

    private val handler = Handler(Looper.getMainLooper())
    private var windowManager: WindowManager? = null
    private var ballView: View? = null
    private var ballParams: WindowManager.LayoutParams? = null
    private var lastSwipeAt = 0L
    private var lastAutoAt = 0L
    // 日志节流：同一类"未触发"原因不刷屏，避免日志文件被事件风暴撑爆
    private var lastSkipLogAt = 0L
    // 长按检测：2 秒定时器 + 是否已触发长标的标记
    private var longPressRunnable: Runnable? = null
    private var longPressFired = false

    private fun log(msg: String) {
        AppLogger.log(this, msg)
        Log.d(TAG, msg)
    }

    override fun onServiceConnected() {
        super.onServiceConnected()
        instance = this
        log("服务已连接")
        showBall()
    }

    override fun onDestroy() {
        log("服务被销毁（系统回收或用户关闭）")
        longPressRunnable?.let { handler.removeCallbacks(it) }
        hideBall()
        if (instance === this) instance = null
        super.onDestroy()
    }

    override fun onInterrupt() {
        log("服务被中断 onInterrupt")
    }

    /**
     * 事件回调：只关心窗口内容变化，扫描屏幕上是否出现设定关键词。
     * 找到即自动上滑一次，并进入冷却期。
     *
     * v1.4：冷却从"识别到"的这一刻开始算（与 v1.1 一致），
     * 不再等滑动后才计时，也不再设排队锁——这两点是 v1.3 连滑/不触发的根源。
     */
    override fun onAccessibilityEvent(event: AccessibilityEvent?) {
        val e = event ?: return
        if (e.eventType != AccessibilityEvent.TYPE_WINDOW_CONTENT_CHANGED &&
            e.eventType != AccessibilityEvent.TYPE_WINDOW_STATE_CHANGED
        ) return

        if (!prefs().getBoolean("auto_enabled", true)) {
            skipLog("自动模式已关闭，忽略")
            return
        }

        val now = System.currentTimeMillis()
        val cooldown = prefs().getInt("cooldown", 15) * 1000L
        val elapsed = now - lastAutoAt
        if (elapsed < cooldown) {
            skipLog("冷却中：距上次识别 ${elapsed / 1000}s，需满 ${cooldown / 1000}s，跳过")
            return
        }

        val keyword = prefs().getString("keyword", DEFAULT_KEYWORD) ?: DEFAULT_KEYWORD
        if (keyword.isBlank()) {
            skipLog("关键词为空，不自动触发")
            return
        }

        val root = rootInActiveWindow
        if (root == null) {
            skipLog("读不到当前窗口内容（rootInActiveWindow=null），跳过")
            return
        }

        val matched = try {
            findKeyword(root, keyword)
        } catch (ex: Exception) {
            log("扫描窗口文字时异常：${ex.message}")
            false
        }
        if (!matched) {
            skipLog("本次窗口内容未见「$keyword」")
            return
        }

        // 识别到关键词：立刻置冷却时间戳（v1.1 的稳定做法），防止连滑
        lastAutoAt = now
        val minDelay = prefs().getInt("delay_min", 1)
        val maxDelay = prefs().getInt("delay_max", 5)
        val lo = minDelay.coerceAtLeast(0)
        val hi = maxOf(lo, maxDelay)
        val delaySec = if (lo == hi) lo else Random.nextInt(lo, hi + 1)
        log("识别到「$keyword」→ 随机等待 ${delaySec}s 后上滑（冷却 ${cooldown / 1000}s）")

        handler.postDelayed({
            // 这里只做滑动，不再动冷却时间戳、不再有排队锁
            performSwipe("自动")
        }, delaySec * 1000L)
    }

    /** 节流日志：同类原因 2 秒内只记一次，避免事件风暴撑爆文件 */
    private fun skipLog(msg: String) {
        val now = System.currentTimeMillis()
        if (now - lastSkipLogAt < 2000) return
        lastSkipLogAt = now
        log(msg)
    }

    /** 递归查找节点文字是否包含关键词（同时匹配 text 与 contentDescription） */
    private fun findKeyword(node: AccessibilityNodeInfo?, keyword: String): Boolean {
        node ?: return false
        try {
            val t = node.text?.toString().orEmpty()
            val d = node.contentDescription?.toString().orEmpty()
            if (t.contains(keyword) || d.contains(keyword)) return true
            for (i in 0 until node.childCount) {
                val child = node.getChild(i)
                if (findKeyword(child, keyword)) return true
            }
        } catch (_: Exception) {
        }
        return false
    }

    private fun prefs() = getSharedPreferences("settings", Context.MODE_PRIVATE)

    fun refreshBall() {
        hideBall()
        showBall()
    }

    fun showBall() {
        if (ballView != null) return
        windowManager = getSystemService(WINDOW_SERVICE) as WindowManager

        val size = prefs().getInt("ball_size", 180)
        val alpha = prefs().getInt("ball_alpha", 85)
        val view = BallView(this, size, alpha)

        val lp = WindowManager.LayoutParams(
            size, size,
            WindowManager.LayoutParams.TYPE_ACCESSIBILITY_OVERLAY,
            WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE or
                    WindowManager.LayoutParams.FLAG_LAYOUT_NO_LIMITS,
            PixelFormat.TRANSLUCENT
        )
        lp.gravity = Gravity.TOP or Gravity.START

        val metrics = resources.displayMetrics
        var x = prefs().getInt("ball_x", metrics.widthPixels - size - 24)
        var y = prefs().getInt("ball_y", metrics.heightPixels / 3)
        x = x.coerceIn(0, (metrics.widthPixels - size).coerceAtLeast(0))
        y = y.coerceIn(0, (metrics.heightPixels - size).coerceAtLeast(0))
        lp.x = x
        lp.y = y

        var downX = 0f
        var downY = 0f
        var baseX = x
        var baseY = y
        var moved = false

        // 长按定时器：按住 2 秒不动就认定为长按 → 打开设置页。
        // 用一个可变的动作回调，在 UP/MOVE/CANCEL 时移除，避免误触发。
        longPressRunnable = Runnable {
            if (!moved && !longPressFired) {
                longPressFired = true
                log("悬浮球长按 2 秒 → 打开设置页")
                vibrateLong()
                openSettingsPage()
            }
        }

        view.setOnTouchListener { v, ev ->
            when (ev.actionMasked) {
                MotionEvent.ACTION_DOWN -> {
                    downX = ev.rawX
                    downY = ev.rawY
                    baseX = lp.x
                    baseY = lp.y
                    moved = false
                    longPressFired = false
                    longPressRunnable?.let { handler.postDelayed(it, 2000L) }
                    true
                }
                MotionEvent.ACTION_MOVE -> {
                    val dx = ev.rawX - downX
                    val dy = ev.rawY - downY
                    if (abs(dx) > 8 || abs(dy) > 8) {
                        // 一旦开始拖动就取消长按检测，本次按拖动处理
                        if (!moved) longPressRunnable?.let { handler.removeCallbacks(it) }
                        moved = true
                    }
                    if (moved) {
                        lp.x = (baseX + dx).toInt().coerceIn(0, (metrics.widthPixels - size).coerceAtLeast(0))
                        lp.y = (baseY + dy).toInt().coerceIn(0, (metrics.heightPixels - size).coerceAtLeast(0))
                        runCatching { windowManager?.updateViewLayout(v, lp) }
                    }
                    true
                }
                MotionEvent.ACTION_UP -> {
                    longPressRunnable?.let { handler.removeCallbacks(it) }
                    when {
                        longPressFired -> {
                            // 长按已触发过（打开设置页），本次不再上滑
                        }
                        !moved -> {
                            performSwipe("短按悬浮球")
                        }
                        else -> {
                            prefs().edit().putInt("ball_x", lp.x).putInt("ball_y", lp.y).apply()
                        }
                    }
                    v.performClick()
                    true
                }
                MotionEvent.ACTION_CANCEL -> {
                    longPressRunnable?.let { handler.removeCallbacks(it) }
                    true
                }
                else -> false
            }
        }

        runCatching {
            windowManager?.addView(view, lp)
            ballView = view
            ballParams = lp
            log("悬浮球已显示（${size}px）")
        }.onFailure {
            log("悬浮球添加失败：${it.message}")
        }
    }

    fun hideBall() {
        longPressRunnable?.let { handler.removeCallbacks(it) }
        ballView?.let { runCatching { windowManager?.removeView(it) } }
        ballView = null
        ballParams = null
    }

    fun isBallShown(): Boolean = ballView != null

    /** 执行且仅执行一次上滑手势 */
    fun performSwipe(source: String = "手动") {
        val now = System.currentTimeMillis()
        if (now - lastSwipeAt < 250) {
            log("$source 上滑被 250ms 防抖拦截")
            return
        }
        lastSwipeAt = now

        val p = prefs()
        val duration = p.getInt("duration", 260).coerceIn(100, 1200)
        val startRatio = p.getInt("start_ratio", 76) / 100f
        val endRatio = p.getInt("end_ratio", 22) / 100f
        val jitter = p.getBoolean("jitter", true)

        val m = resources.displayMetrics
        val w = m.widthPixels.toFloat()
        val h = m.heightPixels.toFloat()
        val offset = if (jitter) Random.nextInt(-9, 10).toFloat() else 0f
        val x = (w / 2f + offset).coerceIn(12f, (w - 12f).coerceAtLeast(12f))

        val path = Path()
        path.moveTo(x, h * startRatio)
        path.lineTo(x + offset / 2f, h * endRatio)

        val gesture = GestureDescription.Builder()
            .addStroke(GestureDescription.StrokeDescription(path, 0, duration.toLong()))
            .build()

        log("$source 发起上滑手势（时长 ${duration}ms，起点 ${(startRatio * 100).toInt()}%→终点 ${(endRatio * 100).toInt()}%）")
        dispatchGesture(gesture, object : AccessibilityService.GestureResultCallback() {
            override fun onCompleted(gestureDescription: GestureDescription?) {
                log("上滑手势完成 ✓")
            }
            override fun onCancelled(gestureDescription: GestureDescription?) {
                log("上滑手势被取消 ✗（系统/前台应用拦截）")
            }
        }, handler)

        if (p.getBoolean("vibrate", true)) vibrate()
    }

    private fun vibrate() {
        val v = getSystemService(VIBRATOR_SERVICE) as? Vibrator ?: return
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            v.vibrate(VibrationEffect.createOneShot(25, 70))
        } else {
            @Suppress("DEPRECATION")
            v.vibrate(25)
        }
    }

    /** 长按触发时的较长震动反馈，让用户知道"已经识别到长按" */
    private fun vibrateLong() {
        val v = getSystemService(VIBRATOR_SERVICE) as? Vibrator ?: return
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            v.vibrate(VibrationEffect.createOneShot(90, VibrationEffect.DEFAULT_AMPLITUDE))
        } else {
            @Suppress("DEPRECATION")
            v.vibrate(90)
        }
    }

    /** 从无障碍服务里打开设置页（MainActivity）。服务不是 Activity，必须带 NEW_TASK */
    private fun openSettingsPage() {
        try {
            val intent = Intent(this, MainActivity::class.java)
            intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_SINGLE_TOP)
            intent.putExtra("from_guide", true)   // 避免又弹必读页
            startActivity(intent)
        } catch (e: Exception) {
            log("打开设置页失败：${e.message}")
        }
    }

    /** 圆形悬浮球：蓝色底 + 白色上箭头 */
    private class BallView(context: Context, private val sizePx: Int, private val alpha: Int) : View(context) {
        private val paint = Paint(Paint.ANTI_ALIAS_FLAG)

        override fun onDraw(canvas: Canvas) {
            super.onDraw(canvas)
            val c = sizePx / 2f
            paint.style = Paint.Style.FILL
            paint.color = Color.parseColor("#455A9E")
            paint.alpha = alpha
            canvas.drawCircle(c, c, c - 3f, paint)

            paint.style = Paint.Style.STROKE
            paint.color = Color.WHITE
            paint.alpha = 255
            paint.strokeWidth = (sizePx / 17f).coerceAtLeast(3f)
            paint.strokeCap = Paint.Cap.ROUND
            paint.strokeJoin = Paint.Join.ROUND

            val p = Path()
            p.moveTo(c, c * 1.42f)
            p.lineTo(c, c * 0.60f)
            p.moveTo(c * 0.62f, c * 0.98f)
            p.lineTo(c, c * 0.52f)
            p.lineTo(c * 1.38f, c * 0.98f)
            canvas.drawPath(p, paint)
        }
    }
}
