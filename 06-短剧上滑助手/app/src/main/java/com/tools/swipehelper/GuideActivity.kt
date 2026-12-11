package com.tools.swipehelper

import android.app.Activity
import android.content.Context
import android.content.Intent
import android.graphics.Color
import android.os.Build
import android.os.Bundle
import android.view.ViewTreeObserver
import android.widget.Button
import android.widget.CheckBox
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import android.widget.Toast

/**
 * 使用说明页。
 * 强制模式（mandatory=true）：前三次打开时进入，必须滚动到底部并勾选「我已完整阅读」
 *   才能点确认进入主界面；按返回键视为放弃使用，直接退出应用。
 * 普通模式：从主界面菜单进入，随时可关闭。
 */
class GuideActivity : Activity() {

    private var mandatory = false
    private lateinit var scroll: ScrollView
    private lateinit var checkRead: CheckBox
    private lateinit var btnConfirm: Button
    private var reachedBottom = false

    private fun prefs() = getSharedPreferences("settings", Context.MODE_PRIVATE)

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        mandatory = intent.getBooleanExtra("mandatory", false)
        val readCount = prefs().getInt("guide_read_count", 0)

        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setBackgroundColor(Color.parseColor("#F5F6FA"))
        }
        setContentView(root)

        val title = TextView(this).apply {
            text = if (mandatory) "必读提示（第 ${(readCount + 1).coerceAtMost(3)}/3 次）"
                   else "使用说明"
            textSize = 20f
            setTextColor(Color.parseColor("#1A1A1A"))
            setPadding(20, 24, 20, 8)
        }
        root.addView(title)

        val subtitle = TextView(this).apply {
            text = if (mandatory) "请完整阅读以下说明，读完后勾选确认，方可继续使用软件。"
                   else "账号安全与限流应对部分请务必读完。"
            textSize = 13f
            setTextColor(Color.parseColor("#C62828"))
            setPadding(20, 0, 20, 10)
        }
        root.addView(subtitle)

        scroll = ScrollView(this).apply {
            setBackgroundColor(Color.parseColor("#FFFFFF"))
        }
        val content = TextView(this).apply {
            text = GuideText.CONTENT
            textSize = 14f
            setTextColor(Color.parseColor("#333333"))
            setPadding(20, 16, 20, 24)
            setLineSpacing(4f, 1.15f)
        }
        scroll.addView(content)
        root.addView(scroll, LinearLayout.LayoutParams(
            LinearLayout.LayoutParams.MATCH_PARENT, 0, 1f
        ).apply { leftMargin = 16; rightMargin = 16 })

        checkRead = CheckBox(this).apply {
            text = "我已完整阅读以上说明"
            textSize = 14f
            setTextColor(Color.parseColor("#333333"))
            isEnabled = false
            setPadding(20, 12, 20, 12)
        }
        root.addView(checkRead)

        btnConfirm = Button(this).apply {
            text = if (mandatory) "确认并继续使用" else "关闭"
            isEnabled = false
            setOnClickListener {
                if (mandatory) {
                    val cur = prefs().getInt("guide_read_count", 0)
                    prefs().edit().putInt("guide_read_count", cur + 1).apply()
                    val intent = Intent(this@GuideActivity, MainActivity::class.java)
                    intent.putExtra("from_guide", true)
                    startActivity(intent)
                }
                finish()
            }
        }
        root.addView(btnConfirm, LinearLayout.LayoutParams(
            LinearLayout.LayoutParams.MATCH_PARENT,
            LinearLayout.LayoutParams.WRAP_CONTENT
        ).apply { leftMargin = 20; rightMargin = 20; bottomMargin = 20 })

        checkRead.setOnCheckedChangeListener { _, checked ->
            btnConfirm.isEnabled = checked && reachedBottom
        }

        // 滚动到底部才允许勾选（内容不足一屏时直接允许）
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M) {
            scroll.setOnScrollChangeListener { v, _, scrollY, _, _ ->
                val sv = v as ScrollView
                val child = sv.getChildAt(0) ?: return@setOnScrollChangeListener
                if (scrollY + sv.height >= child.height - 8) {
                    reachedBottom = true
                    checkRead.isEnabled = true
                }
            }
        }
        scroll.viewTreeObserver.addOnGlobalLayoutListener(object : ViewTreeObserver.OnGlobalLayoutListener {
            override fun onGlobalLayout() {
                val child = scroll.getChildAt(0) ?: return
                if (child.height <= scroll.height + 8) {
                    reachedBottom = true
                    checkRead.isEnabled = true
                }
                scroll.viewTreeObserver.removeOnGlobalLayoutListener(this)
            }
        })
    }

    /**
     * 强制模式下按返回键：视为放弃使用，退出应用，不允许跳过必读说明。
     */
    @Deprecated("Deprecated in Java")
    override fun onBackPressed() {
        if (mandatory) {
            Toast.makeText(this, "请先读完说明并勾选确认", Toast.LENGTH_SHORT).show()
            finishAffinity()
        } else {
            super.onBackPressed()
        }
    }
}
