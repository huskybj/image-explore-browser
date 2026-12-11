package com.tools.swipehelper

import android.app.Activity
import android.content.Context
import android.content.Intent
import android.graphics.Color
import android.os.Bundle
import android.provider.Settings
import android.view.View
import android.view.ViewGroup
import android.widget.Button
import android.widget.CheckBox
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.SeekBar
import android.widget.TextView
import android.widget.Toast

class MainActivity : Activity() {

    private lateinit var statusText: TextView
    private lateinit var btnEnable: Button
    private lateinit var btnTest: Button

    private fun prefs() = getSharedPreferences("settings", Context.MODE_PRIVATE)

    /** 旧版本升级到 v1.3：把仍是出厂默认值的项迁移到新默认值，用户手动改过的不动 */
    private fun migrateDefaults() {
        val p = prefs()
        if (p.getBoolean("migrated_v13", false)) return
        val e = p.edit()
        if (p.getInt("cooldown", 6) == 6) e.putInt("cooldown", 15)
        if (p.getInt("ball_size", 60) == 60) e.putInt("ball_size", 180)
        e.putBoolean("migrated_v13", true).apply()
    }

    override fun onResume() {
        super.onResume()
        updateStatus()
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        // 一次性升级迁移：旧版悬浮球默认 60 → 新版三倍 180、冷却默认 6 → 15
        migrateDefaults()

        // 前三次打开：强制进入必读说明页，读完确认后方可使用
        val fromGuide = intent.getBooleanExtra("from_guide", false)
        val readCount = prefs().getInt("guide_read_count", 0)
        if (!fromGuide && readCount < 3) {
            val intent = Intent(this, GuideActivity::class.java)
            intent.putExtra("mandatory", true)
            startActivity(intent)
            finish()
            return
        }

        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setBackgroundColor(Color.parseColor("#F5F6FA"))
        }
        val scroll = ScrollView(this).apply {
            layoutParams = ViewGroup.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.MATCH_PARENT
            )
            addView(root)
        }
        setContentView(scroll)

        root.addView(title("上滑助手 v1.5"))
        root.addView(note(
            "悬浮球常驻显示（开启无障碍服务后自动出现）。\n" +
                    "短按悬浮球 = 上滑一次；长按 2 秒 = 打开本设置页。\n" +
                    "自动模式：屏幕出现设定提示文字 → 自动上滑一次。"
        ))

        statusText = TextView(this).apply {
            textSize = 15f
            setTextColor(Color.parseColor("#333333"))
            setPadding(0, 8, 0, 8)
        }
        root.addView(statusText)

        btnEnable = Button(this).apply {
            text = "① 开启无障碍服务"
            setOnClickListener { openAccessibilitySettings() }
        }
        root.addView(fullWidth(btnEnable))

        btnTest = Button(this).apply {
            text = "试一下（立即上滑一次）"
            setOnClickListener {
                if (isAccessibilityEnabled()) {
                    SwipeAccessibilityService.instance?.performSwipe()
                    toast("已上滑一次")
                } else {
                    toast("请先开启无障碍服务")
                }
            }
        }
        root.addView(fullWidth(btnTest))

        val btnGuide = Button(this).apply {
            text = "使用说明（账号安全 / 限流应对）"
            setOnClickListener { openGuide(false) }
        }
        root.addView(fullWidth(btnGuide))

        val btnLog = Button(this).apply {
            text = "运行日志（排查为什么没上滑）"
            setOnClickListener { openLogDialog() }
        }
        root.addView(fullWidth(btnLog))

        root.addView(section("自动识别"))
        root.addView(makeCheck("启用自动上滑（识别到提示文字时）", "auto_enabled", true))
        root.addView(makeKeywordInput())
        root.addView(note("提示：不同短剧 App 的文字可能略有差异，可按屏幕上实际显示的字样修改。"))
        root.addView(makeSeek("识别后最短延迟（秒）", "delay_min", 0, 10, 1, 1))
        root.addView(makeSeek("识别后最长延迟（秒）", "delay_max", 1, 15, 5, 1))
        root.addView(note("每次识别到文字后，将在这个区间内随机等待几秒再上滑。"))
        root.addView(makeSeek("触发后冷却（秒）", "cooldown", 3, 30, 15, 1))
        root.addView(note("默认 15 秒，两次自动上滑的最短间隔；按实测可调得更长，进一步防连滑。"))

        root.addView(section("手势参数"))
        root.addView(makeSeek("滑动时长（毫秒）", "duration", 100, 800, 260, 20))
        root.addView(makeSeek("起点高度（%屏高）", "start_ratio", 55, 90, 76, 1))
        root.addView(makeSeek("终点高度（%屏高）", "end_ratio", 5, 40, 22, 1))
        root.addView(makeSeek("悬浮球大小（像素）", "ball_size", 40, 280, 180, 10))
        root.addView(makeSeek("悬浮球透明度（%）", "ball_alpha", 30, 100, 85, 5))

        root.addView(section("其他"))
        root.addView(makeCheck("手势轻微随机（更接近真人）", "jitter", true))
        root.addView(makeCheck("点击时轻微震动反馈", "vibrate", true))

        root.addView(section("提示"))
        root.addView(note(
            "账号安全与限流应对详见【使用说明】按钮。建议控制每日使用量，切勿高频使用。"
        ))

        updateStatus()
    }

    private fun updateStatus() {
        val on = isAccessibilityEnabled()
        statusText.text = if (on) "无障碍服务：已开启 ✓" else "无障碍服务：未开启 ✗（请先开启）"
        statusText.setTextColor(Color.parseColor(if (on) "#2E7D32" else "#C62828"))
        btnEnable.isEnabled = !on
        btnTest.isEnabled = on
    }

    private fun isAccessibilityEnabled(): Boolean {
        return try {
            val expected = packageName + "/" + SwipeAccessibilityService::class.java.name
            val setting = Settings.Secure.getString(
                contentResolver,
                Settings.Secure.ENABLED_ACCESSIBILITY_SERVICES
            ) ?: return false
            setting.split(':').any {
                it.equals(expected, ignoreCase = true) ||
                        it.contains(SwipeAccessibilityService::class.java.name, ignoreCase = true)
            }
        } catch (_: Exception) {
            false
        }
    }

    private fun openGuide(mandatory: Boolean) {
        val intent = Intent(this, GuideActivity::class.java)
        intent.putExtra("mandatory", mandatory)
        startActivity(intent)
    }

    /** 运行日志弹窗：查看 / 复制 / 清空，方便用户反馈"为什么没上滑" */
    private fun openLogDialog() {
        val ctx = this
        val scroll = ScrollView(ctx)
        val tv = TextView(ctx).apply {
            text = AppLogger.read(ctx)
            textSize = 12f
            setTextColor(Color.parseColor("#222222"))
            setPadding(24, 20, 24, 20)
            setTextIsSelectable(true)
        }
        scroll.addView(tv)
        scroll.setBackgroundColor(Color.WHITE)

        val bar = LinearLayout(ctx).apply {
            orientation = LinearLayout.HORIZONTAL
            setPadding(20, 12, 20, 12)
        }
        val btnRefresh = Button(ctx).apply {
            text = "刷新"
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
            setOnClickListener { tv.text = AppLogger.read(ctx) }
        }
        val btnCopy = Button(ctx).apply {
            text = "复制全部"
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
            setOnClickListener {
                try {
                    val cm = getSystemService(Context.CLIPBOARD_SERVICE) as android.content.ClipboardManager
                    cm.setPrimaryClip(android.content.ClipData.newPlainText("run_log", tv.text))
                    toast("已复制，可粘贴发给助手排查")
                } catch (_: Exception) {
                    toast("复制失败，可长按文字手动选择")
                }
            }
        }
        val btnClear = Button(ctx).apply {
            text = "清空"
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
            setOnClickListener {
                AppLogger.clear(ctx)
                tv.text = AppLogger.read(ctx)
                toast("日志已清空")
            }
        }
        bar.addView(btnRefresh)
        bar.addView(btnCopy)
        bar.addView(btnClear)

        val box = LinearLayout(ctx).apply {
            orientation = LinearLayout.VERTICAL
            addView(scroll, LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f
            ))
            addView(bar, LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT
            ))
        }

        android.app.AlertDialog.Builder(ctx)
            .setTitle("运行日志")
            .setMessage("记录每次识别、冷却、滑动结果。若自动上滑不正常，点「复制全部」发给助手即可定位。")
            .setView(box)
            .setPositiveButton("关闭", null)
            .show()
    }

    private fun openAccessibilitySettings() {
        try {
            val intent = Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS)
            intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            startActivity(intent)
        } catch (_: Exception) {
            toast("无法打开设置，请手动进入 系统设置 → 辅助功能")
        }
    }

    private fun title(text: String): TextView = TextView(this).apply {
        this.text = text
        textSize = 22f
        setTextColor(Color.parseColor("#1A1A1A"))
        setPadding(20, 24, 20, 6)
    }

    private fun section(text: String): TextView = TextView(this).apply {
        this.text = text
        textSize = 16f
        setTextColor(Color.parseColor("#455A9E"))
        setPadding(20, 20, 20, 6)
    }

    private fun note(text: String): TextView = TextView(this).apply {
        this.text = text
        textSize = 13f
        setTextColor(Color.parseColor("#666666"))
        setPadding(20, 6, 20, 10)
    }

    private fun fullWidth(v: View): View {
        v.layoutParams = LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT,
            ViewGroup.LayoutParams.WRAP_CONTENT
        ).apply { leftMargin = 20; rightMargin = 20; topMargin = 6; bottomMargin = 6 }
        return v
    }

    private fun makeSeek(
        label: String, key: String, min: Int, max: Int, def: Int, step: Int
    ): View {
        val wrap = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(20, 8, 20, 8)
        }
        val p = prefs()
        val cur = p.getInt(key, def)
        val valueText = TextView(this).apply {
            text = "$label：$cur"
            textSize = 14f
            setTextColor(Color.parseColor("#333333"))
        }
        val seek = SeekBar(this).apply {
            this.max = (max - min) / step
            progress = (cur - min) / step
        }
        seek.setOnSeekBarChangeListener(object : SeekBar.OnSeekBarChangeListener {
            override fun onProgressChanged(s: SeekBar?, progress: Int, fromUser: Boolean) {
                val v = min + progress * step
                valueText.text = "$label：$v"
                if (fromUser) {
                    prefs().edit().putInt(key, v).apply()
                    if (key.startsWith("ball_")) SwipeAccessibilityService.instance?.refreshBall()
                }
            }
            override fun onStartTrackingTouch(s: SeekBar?) {}
            override fun onStopTrackingTouch(s: SeekBar?) {}
        })
        wrap.addView(valueText)
        wrap.addView(seek, LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT
        ))
        return wrap
    }

    private fun makeKeywordInput(): View {
        val wrap = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(20, 8, 20, 8)
        }
        val label = TextView(this).apply {
            text = "识别关键词"
            textSize = 14f
            setTextColor(Color.parseColor("#333333"))
        }
        val input = EditText(this).apply {
            setText(prefs().getString("keyword", SwipeAccessibilityService.DEFAULT_KEYWORD))
            textSize = 15f
            setTextColor(Color.parseColor("#222222"))
            setSingleLine(true)
            setBackgroundResource(android.R.drawable.edit_text)
            setPadding(16, 12, 16, 12)
        }
        input.setOnFocusChangeListener { _, hasFocus ->
            if (!hasFocus) {
                val v = input.text.toString().trim()
                prefs().edit().putString("keyword", v).apply()
                if (v.isEmpty()) toast("关键词留空则不会自动触发")
            }
        }
        wrap.addView(label)
        wrap.addView(input, LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT
        ).apply { topMargin = 6 })
        return wrap
    }

    private fun makeCheck(label: String, key: String, def: Boolean): View {
        val check = CheckBox(this).apply {
            text = label
            isChecked = prefs().getBoolean(key, def)
            setTextColor(Color.parseColor("#333333"))
            textSize = 14f
            setPadding(20, 6, 20, 6)
        }
        check.setOnCheckedChangeListener { _, v ->
            prefs().edit().putBoolean(key, v).apply()
        }
        return check
    }

    private fun toast(msg: String) {
        Toast.makeText(this, msg, Toast.LENGTH_SHORT).show()
    }
}
