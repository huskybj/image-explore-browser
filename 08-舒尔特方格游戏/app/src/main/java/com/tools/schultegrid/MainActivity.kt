package com.tools.schultegrid

import android.app.Activity
import android.app.AlertDialog
import android.content.Intent
import android.graphics.Color
import android.graphics.Typeface
import android.os.Bundle
import android.text.InputType
import android.view.Gravity
import android.widget.Button
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.SeekBar
import android.widget.TextView
import android.widget.Toast
import java.util.Locale

/** 主页面：玩法介绍 + 设计者信息 + 难度设置 + 开始按钮。返回键退出需确认并清空后台。 */
class MainActivity : Activity() {

    private lateinit var countEdit: EditText
    private lateinit var sizeSeek: SeekBar
    private lateinit var sizeLabel: TextView
    private lateinit var shapeSeek: SeekBar
    private lateinit var shapeLabel: TextView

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

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setBackgroundColor(Color.parseColor("#F4F6FB"))
            setPadding(40, 30, 40, 28)
        }
        setContentView(ScrollView(this).apply { addView(root) })

        // 标题
        root.addView(tv("舒尔特方格", 28f, "#26324A", true, Gravity.CENTER).apply { setPadding(0, 6, 0, 4) }, lpWrap())
        root.addView(tv("—— 练专注 · 练眼力 · 练反应 ——", 13f, "#8492AC", false, Gravity.CENTER).apply { setPadding(0, 0, 0, 18) }, lpWrap())

        // 玩法介绍卡片
        val intro = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setBackgroundColor(Color.WHITE)
            setPadding(24, 20, 24, 20)
        }
        intro.addView(tv("怎么玩", 16f, "#3F6FE8", true), lpWrap())
        intro.addView(tv(
            "正方形画面里分成若干小图形，每个图形里随机写着一个数字（1~N）。\n" +
            "从 1 开始，按 1 → 2 → 3 → …… 的顺序依次点击，点完即通关。\n" +
            "点对了变绿并进入下一个，点错了红闪一下记一次错误，用时越短越好。",
            14f, "#44516B"
        ).apply { setPadding(0, 8, 0, 0); setLineSpacing(0f, 1.25f) }, lpWrap())
        root.addView(intro, lpWrap().apply { topMargin = 2; bottomMargin = 18 })

        // 数量
        root.addView(tv("① 小图形数量（15~100，自行填写）", 15f, "#33415C", true), lpWrap())
        countEdit = EditText(this).apply {
            inputType = InputType.TYPE_CLASS_NUMBER
            setText("25")
            textSize = 18f
            setTextColor(Color.parseColor("#26324A"))
            setBackgroundColor(Color.WHITE)
            setPadding(20, 12, 20, 12)
            gravity = Gravity.CENTER
        }
        root.addView(countEdit, lpWrap().apply { topMargin = 4 })

        // 第二项：块的大小（切点偏移幅度）
        sizeLabel = tv("② 块的大小：大小悬殊（挑战盘）", 15f, "#33415C", true).apply { setPadding(0, 16, 0, 4) }
        root.addView(sizeLabel, lpWrap())
        sizeSeek = SeekBar(this).apply { max = 100; progress = 80 }
        root.addView(sizeSeek, lpWrap())
        root.addView(tv("← 大小均匀的小方格　　　大块小碎块混搭 →", 12f, "#98A4B8", false, Gravity.CENTER).apply {
            setPadding(0, 0, 0, 6)
        }, lpWrap())
        sizeSeek.setOnSeekBarChangeListener(simpleListener { p ->
            sizeLabel.text = "② 块的大小：" + when {
                p == 0 -> "规整等分小方格"
                p < 40 -> "略有大小变化（$p%）"
                p < 75 -> "大小不均（$p%）"
                else -> "大小悬殊·挑战盘（$p%）"
            }
        })

        // 第三项：形状多样度（斜切概率）—— 块本身形状多样，但始终无缝铺满
        shapeLabel = tv("③ 形状多样：多种多边形混搭", 15f, "#33415C", true).apply { setPadding(0, 10, 0, 4) }
        root.addView(shapeLabel, lpWrap())
        shapeSeek = SeekBar(this).apply { max = 100; progress = 85 }
        root.addView(shapeSeek, lpWrap())
        root.addView(tv("← 全是四边形　　　　三角形 / 多边形混搭 →", 12f, "#98A4B8", false, Gravity.CENTER).apply {
            setPadding(0, 0, 0, 6)
        }, lpWrap())
        shapeSeek.setOnSeekBarChangeListener(simpleListener { p ->
            shapeLabel.text = "③ 形状多样：" + when {
                p == 0 -> "全是四边形"
                p < 40 -> "少量斜切（$p%）"
                p < 75 -> "多种形状混搭（$p%）"
                else -> "多种多边形（$p%）"
            }
        })

        // 开始按钮
        val startBtn = Button(this).apply {
            text = "开始训练"
            textSize = 18f
            setTextColor(Color.WHITE)
            setBackgroundColor(Color.parseColor("#3F6FE8"))
            setPadding(0, 16, 0, 16)
            setOnClickListener {
                val n = countEdit.text.toString().trim().toIntOrNull()
                if (n == null || n !in 15..100) {
                    Toast.makeText(this@MainActivity, "请输入 15~100 之间的数量", Toast.LENGTH_SHORT).show()
                    return@setOnClickListener
                }
                val intent = Intent(this@MainActivity, GameActivity::class.java).apply {
                    putExtra("count", n)
                    putExtra("sizeVar", sizeSeek.progress / 100f)
                    putExtra("shapeVar", shapeSeek.progress / 100f)
                }
                startActivity(intent)
            }
        }
        root.addView(startBtn, lpWrap().apply { topMargin = 16 })

        // 设计者信息
        root.addView(tv(
            "\n\n——————————————\n散步的哈士奇\n只为你最简单的需求而做！",
            13f, "#A0AAC0", false, Gravity.CENTER
        ).apply { setLineSpacing(0f, 1.3f) }, lpWrap().apply { topMargin = 22 })
    }

    /** 主页面按返回 = 退出确认；确认后清空后台任务 */
    override fun onBackPressed() {
        AlertDialog.Builder(this)
            .setTitle("退出游戏")
            .setMessage("确定要退出舒尔特方格吗？")
            .setPositiveButton("确定退出") { _, _ ->
                finishAndRemoveTask()   // 结束本任务并从后台移除，避免占资源
            }
            .setNegativeButton("再玩一会儿", null)
            .show()
    }

    private fun simpleListener(cb: (Int) -> Unit) = object : SeekBar.OnSeekBarChangeListener {
        override fun onProgressChanged(sb: SeekBar?, p: Int, fromUser: Boolean) = cb(p)
        override fun onStartTrackingTouch(sb: SeekBar?) {}
        override fun onStopTrackingTouch(sb: SeekBar?) {}
    }
}
