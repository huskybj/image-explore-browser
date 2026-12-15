package com.tools.schultegrid

import android.app.Activity
import android.app.AlertDialog
import android.graphics.Color
import android.graphics.Typeface
import android.os.Bundle
import android.view.Gravity
import android.widget.Button
import android.widget.LinearLayout
import android.widget.TextView
import java.util.Locale

/** 游戏页：返回按钮、暂停按钮、统计栏、正方形画布。暂停时深色遮罩盖住游戏画面。 */
class GameActivity : Activity() {

    private lateinit var board: GameBoardView
    private lateinit var tvProgress: TextView
    private lateinit var tvTimer: TextView
    private lateinit var tvMistake: TextView
    private lateinit var pauseBtn: Button

    private var count = 25
    private var sizeVar = 0f
    private var shapeVar = 0f

    private fun fmt(ms: Long): String = String.format(Locale.CHINA, "%.2f", ms / 1000.0)

    private fun lpWrap() = LinearLayout.LayoutParams(
        android.view.ViewGroup.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT)

    private fun tv(text: String, size: Float, color: String, bold: Boolean = false, gravity: Int = Gravity.LEFT) =
        TextView(this).apply {
            this.text = text
            textSize = size
            setTextColor(Color.parseColor(color))
            if (bold) typeface = Typeface.DEFAULT_BOLD
            this.gravity = gravity
        }

    private fun setPauseUi(paused: Boolean) {
        pauseBtn.text = if (paused) "继续" else "暂停"
        pauseBtn.setBackgroundColor(Color.parseColor(if (paused) "#F0A030" else "#3F6FE8"))
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        count = intent.getIntExtra("count", 25)
        sizeVar = intent.getFloatExtra("sizeVar", 0f)
        shapeVar = intent.getFloatExtra("shapeVar", 0f)

        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setBackgroundColor(Color.parseColor("#F4F6FB"))
            setPadding(28, 16, 28, 20)
        }
        setContentView(root)

        // 顶部操作栏：返回
        val topBar = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL; gravity = Gravity.CENTER_VERTICAL; setPadding(0, 0, 0, 6) }
        val backTop = Button(this).apply {
            text = "‹ 返回主页面"
            textSize = 15f
            setTextColor(Color.parseColor("#3F6FE8"))
            setBackgroundColor(Color.parseColor("#E3EBFD"))
            setPadding(16, 8, 16, 8)
            setOnClickListener { finish() }
        }
        backTop.layoutParams = LinearLayout.LayoutParams(
            android.view.ViewGroup.LayoutParams.WRAP_CONTENT, android.view.ViewGroup.LayoutParams.WRAP_CONTENT)
        topBar.addView(backTop)
        root.addView(topBar, lpWrap())

        // 统计栏
        val stats = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL; setPadding(0, 8, 0, 8) }
        tvProgress = tv("下一个 1 / $count", 15f, "#33415C").apply {
            layoutParams = LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1f) }
        tvTimer = tv("0.00 s", 15f, "#3F6FE8", true, Gravity.CENTER).apply {
            layoutParams = LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1f) }
        tvMistake = tv("错误 0", 15f, "#E0644A", false, Gravity.RIGHT).apply {
            layoutParams = LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1f) }
        stats.addView(tvProgress)
        stats.addView(tvTimer)
        stats.addView(tvMistake)
        root.addView(stats, lpWrap())

        // 画布：正方形，占满剩余空间
        board = GameBoardView(this)
        root.addView(board, LinearLayout.LayoutParams(
            android.view.ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f))

        // 底部按钮：暂停 / 重开
        val btnRow = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL; setPadding(0, 12, 0, 0) }
        pauseBtn = Button(this).apply {
            text = "暂停"
            textSize = 15f
            setTextColor(Color.WHITE)
            setBackgroundColor(Color.parseColor("#3F6FE8"))
            layoutParams = LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1f).apply { rightMargin = 6 }
            setOnClickListener {
                if (board.isFinished()) return@setOnClickListener
                if (board.isPaused()) { board.resume(); setPauseUi(false) }
                else { board.pause(); setPauseUi(true) }
            }
        }
        val restartBtn = Button(this).apply {
            text = "重新开始"
            textSize = 15f
            setTextColor(Color.parseColor("#E0644A"))
            setBackgroundColor(Color.parseColor("#FDECE8"))
            layoutParams = LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1f).apply { leftMargin = 6 }
            setOnClickListener {
                board.newGame(count, sizeVar, shapeVar)
                setPauseUi(false)
            }
        }
        btnRow.addView(pauseBtn)
        btnRow.addView(restartBtn)
        root.addView(btnRow, lpWrap())

        board.setCallbacks(
            onProgress = { next, total, ms, mistakes ->
                tvProgress.text = "下一个 $next / $total"
                tvTimer.text = "${fmt(ms)} s"
                tvMistake.text = "错误 $mistakes"
            },
            onFinish = { ms, mistakes, total ->
                val prefs = getSharedPreferences("schulte", MODE_PRIVATE)
                val key = "best_$total"
                val prev = prefs.getLong(key, 0L)
                if (prev == 0L || ms < prev) prefs.edit().putLong(key, ms).apply()
                val best = getSharedPreferences("schulte", MODE_PRIVATE).getLong(key, 0L)
                AlertDialog.Builder(this)
                    .setTitle("完成！")
                    .setMessage("用时：${fmt(ms)} 秒\n错误：$mistakes 次\n格子：$total 个\n最佳：${fmt(best)} 秒")
                    .setPositiveButton("再来一局") { _, _ ->
                        setPauseUi(false)
                        board.newGame(count, sizeVar, shapeVar)
                    }
                    .setNegativeButton("返回主页面") { _, _ -> finish() }
                    .setOnCancelListener { finish() }
                    .show()
            }
        )

        board.newGame(count, sizeVar, shapeVar)
    }

    /** 游戏页返回键：回主页面（不退出程序） */
    override fun onBackPressed() = finish()

    override fun onPause() {
        super.onPause()
        if (::board.isInitialized && !board.isFinished() && !board.isPaused()) {
            board.pause()
            setPauseUi(true)
        }
    }
}
