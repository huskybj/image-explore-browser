package com.tools.memoryflip

import android.graphics.Canvas
import android.graphics.Color
import android.graphics.Paint
import android.graphics.Path
import android.graphics.RectF
import kotlin.math.PI

/**
 * 四类牌面图案的矢量绘制引擎。
 * 全部用 Canvas 路径绘制，不依赖 emoji / 特殊字体，各机型显示一致。
 * 每个图案用 faceId(lib, idx) 编码；绘制到给定方形区域 [x,y,size]。
 */
object CardArt {
    const val LIB_POKE = 0
    const val LIB_MAHJONG = 1
    const val LIB_YANG = 2
    const val LIB_FRUIT = 3
    const val LIB_COUNT = 4

    val LIB_NAMES = arrayOf("扑克牌", "麻将牌", "羊了个羊风格", "蔬菜水果")

    fun libCount(lib: Int): Int = when (lib) {
        LIB_POKE -> 54      // 4花色×13 + 大小王
        LIB_MAHJONG -> 34   // 万条筒各9 + 风4 + 箭3
        LIB_YANG -> 24
        LIB_FRUIT -> 24
        else -> 0
    }

    fun faceId(lib: Int, idx: Int): Int = (lib shl 8) or idx
    fun libOf(id: Int): Int = id shr 8
    fun idxOf(id: Int): Int = id and 0xFF

    /** 从选中的库生成图案池（每个不同图案一项） */
    fun pool(libs: Collection<Int>): List<Int> {
        val out = mutableListOf<Int>()
        for (lib in libs.sorted()) for (i in 0 until libCount(lib)) out.add(faceId(lib, i))
        return out
    }

    // ---------- 画笔 ----------
    private val fill = Paint(Paint.ANTI_ALIAS_FLAG).apply { style = Paint.Style.FILL }
    private val stroke = Paint(Paint.ANTI_ALIAS_FLAG).apply { style = Paint.Style.STROKE }
    private val tp = Paint(Paint.ANTI_ALIAS_FLAG).apply { textAlign = Paint.Align.CENTER }

    private fun rect(c: Canvas, l: Float, t: Float, r: Float, b: Float, color: Int) {
        fill.color = color; c.drawRect(l, t, r, b, fill)
    }
    private fun rrect(c: Canvas, l: Float, t: Float, r: Float, b: Float, rad: Float, color: Int) {
        fill.color = color; c.drawRoundRect(RectF(l, t, r, b), rad, rad, fill)
    }
    private fun rstroke(c: Canvas, l: Float, t: Float, r: Float, b: Float, rad: Float, color: Int, w: Float) {
        stroke.color = color; stroke.strokeWidth = w; c.drawRoundRect(RectF(l, t, r, b), rad, rad, stroke)
    }
    private fun circle(c: Canvas, cx: Float, cy: Float, rad: Float, color: Int) {
        fill.color = color; c.drawCircle(cx, cy, rad, fill)
    }
    private fun ellipse(c: Canvas, l: Float, t: Float, r: Float, b: Float, color: Int) {
        fill.color = color; c.drawOval(RectF(l, t, r, b), fill)
    }
    private fun line(c: Canvas, x1: Float, y1: Float, x2: Float, y2: Float, color: Int, w: Float) {
        stroke.color = color; stroke.strokeWidth = w; stroke.strokeCap = Paint.Cap.ROUND
        c.drawLine(x1, y1, x2, y2, stroke)
    }
    private fun text(c: Canvas, s: String, cx: Float, cy: Float, size: Float, color: Int, bold: Boolean = false) {
        tp.textSize = size; tp.color = color; tp.isFakeBoldText = bold
        val fm = tp.fontMetrics
        c.drawText(s, cx, cy - (fm.ascent + fm.descent) / 2f, tp)
    }
    private fun poly(c: Canvas, pts: FloatArray, color: Int) {
        val p = Path(); p.moveTo(pts[0], pts[1])
        var i = 2
        while (i < pts.size) { p.lineTo(pts[i], pts[i + 1]); i += 2 }
        p.close(); fill.color = color; c.drawPath(p, fill)
    }
    private fun star(c: Canvas, cx: Float, cy: Float, rOut: Float, rIn: Float, points: Int, color: Int) {
        val p = Path()
        for (i in 0 until points * 2) {
            val r = if (i % 2 == 0) rOut else rIn
            val a = (i * PI / points - PI / 2)
            val x = cx + r * Math.cos(a).toFloat(); val y = cy + r * Math.sin(a).toFloat()
            if (i == 0) p.moveTo(x, y) else p.lineTo(x, y)
        }
        p.close(); fill.color = color; c.drawPath(p, fill)
    }
    private fun heart(c: Canvas, cx: Float, cy: Float, s: Float, color: Int, up: Boolean = true) {
        val p = Path()
        if (up) {
            p.moveTo(cx, cy + s * 0.36f)
            p.cubicTo(cx - s * 1.2f, cy - s * 0.18f, cx - s * 0.5f, cy - s * 0.92f, cx, cy - s * 0.34f)
            p.cubicTo(cx + s * 0.5f, cy - s * 0.92f, cx + s * 1.2f, cy - s * 0.18f, cx, cy + s * 0.36f)
        } else {
            p.moveTo(cx, cy - s * 0.36f)
            p.cubicTo(cx - s * 1.2f, cy + s * 0.18f, cx - s * 0.5f, cy + s * 0.92f, cx, cy + s * 0.34f)
            p.cubicTo(cx + s * 0.5f, cy + s * 0.92f, cx + s * 1.2f, cy + s * 0.18f, cx, cy - s * 0.36f)
        }
        p.close(); fill.color = color; c.drawPath(p, fill)
    }

    /** 绘制一张牌面到方形区域 */
    fun drawFace(c: Canvas, id: Int, x: Float, y: Float, size: Float) {
        c.save()
        c.translate(x, y)
        c.scale(size / 100f, size / 100f)
        when (libOf(id)) {
            LIB_POKE -> drawPoke(c, idxOf(id))
            LIB_MAHJONG -> drawMahjong(c, idxOf(id))
            LIB_YANG -> drawYang(c, idxOf(id))
            LIB_FRUIT -> drawFruit(c, idxOf(id))
        }
        c.restore()
    }

    // ==================== 扑克牌 ====================
    private val ranks = arrayOf("A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K")
    private val RED = Color.parseColor("#D32F2F")
    private val BLACK = Color.parseColor("#212121")

    private fun drawPoke(c: Canvas, idx: Int) {
        rrect(c, 4f, 2f, 96f, 98f, 7f, Color.WHITE)
        rstroke(c, 4f, 2f, 96f, 98f, 7f, Color.parseColor("#CFD8DC"), 1.5f)
        if (idx >= 52) { // 大小王
            val big = idx == 53
            val col = if (big) RED else Color.parseColor("#546E7A")
            star(c, 50f, 30f, 16f, 7f, 5, if (big) Color.parseColor("#FFCA28") else Color.parseColor("#90A4AE"))
            text(c, if (big) "大" else "小", 50f, 30f, 18f, Color.WHITE, true)
            text(c, "JOKER", 50f, 64f, 15f, col, true)
            return
        }
        val suit = idx / 13
        val rank = idx % 13
        val col = if (suit == 1 || suit == 2) RED else BLACK
        text(c, ranks[rank], 18f, 22f, 21f, col, true)
        drawSuit(c, suit, 18f, 37f, 12f, col)
        drawSuit(c, suit, 50f, 60f, 34f, col)
    }

    private fun drawSuit(c: Canvas, suit: Int, cx: Float, cy: Float, s: Float, col: Int) {
        when (suit) {
            0 -> { // 黑桃：倒心 + 柄
                heart(c, cx, cy - s * 0.15f, s * 0.46f, col, up = false)
                poly(c, floatArrayOf(cx - s * 0.10f, cy + s * 0.18f, cx + s * 0.10f, cy + s * 0.18f,
                    cx + s * 0.26f, cy + s * 0.46f, cx - s * 0.26f, cy + s * 0.46f), col)
            }
            1 -> heart(c, cx, cy, s * 0.5f, col, up = true) // 红桃
            2 -> poly(c, floatArrayOf(cx, cy - s * 0.5f, cx + s * 0.42f, cy,
                cx, cy + s * 0.5f, cx - s * 0.42f, cy), col) // 方片
            3 -> { // 梅花：三圆 + 柄
                circle(c, cx, cy - s * 0.24f, s * 0.26f, col)
                circle(c, cx - s * 0.26f, cy + s * 0.1f, s * 0.26f, col)
                circle(c, cx + s * 0.26f, cy + s * 0.1f, s * 0.26f, col)
                poly(c, floatArrayOf(cx - s * 0.10f, cy + s * 0.2f, cx + s * 0.10f, cy + s * 0.2f,
                    cx + s * 0.24f, cy + s * 0.5f, cx - s * 0.24f, cy + s * 0.5f), col)
            }
        }
    }

    // ==================== 麻将 ====================
    private val mjGreen = Color.parseColor("#2E7D32")
    private val mjBlue = Color.parseColor("#1565C0")
    private val mjRed = Color.parseColor("#C62828")

    private fun drawMahjong(c: Canvas, idx: Int) {
        rrect(c, 6f, 4f, 94f, 96f, 7f, Color.parseColor("#FFFBEF"))
        rstroke(c, 6f, 4f, 94f, 96f, 7f, mjGreen, 2f)
        rrect(c, 12f, 87f, 88f, 92f, 2f, mjGreen)
        when {
            idx < 27 -> {
                val kind = idx / 9; val n = idx % 9 + 1
                when (kind) {
                    0 -> { text(c, "$n", 50f, 40f, 32f, mjRed, true); text(c, "万", 50f, 70f, 26f, mjBlue, true) }
                    1 -> drawBamboo(c, n)
                    2 -> drawDots(c, n)
                }
            }
            idx < 31 -> {
                val names = arrayOf("東", "南", "西", "北")
                text(c, names[idx - 27], 50f, 55f, 40f, BLACK, true)
            }
            else -> when (idx - 31) {
                0 -> text(c, "中", 50f, 55f, 40f, mjRed, true)
                1 -> text(c, "發", 50f, 55f, 40f, mjGreen, true)
                2 -> { stroke.color = mjBlue; stroke.strokeWidth = 3f
                    c.drawRect(30f, 30f, 70f, 70f, stroke) }
            }
        }
    }

    private fun drawBamboo(c: Canvas, n: Int) {
        if (n == 1) { // 一条画小鸟
            ellipse(c, 40f, 34f, 62f, 66f, mjGreen)
            circle(c, 60f, 40f, 7f, mjGreen)
            poly(c, floatArrayOf(62f, 40f, 76f, 44f, 62f, 48f), Color.parseColor("#FFB300"))
            text(c, "一", 50f, 78f, 16f, mjGreen, true)
            return
        }
        val cols = if (n <= 3) n else if (n <= 6) 3 else 3
        val rows = (n + cols - 1) / cols
        val bw = 12f; val bh = 18f; val gapX = 22f; val gapY = 22f
        val startX = 50f - (cols - 1) * gapX / 2f
        val startY = 50f - (rows - 1) * gapY / 2f
        var k = 0
        for (r in 0 until rows) for (cc in 0 until cols) {
            if (k >= n) break
            val x = startX + cc * gapX; val y = startY + r * gapY
            rrect(c, x - bw / 2, y - bh / 2, x + bw / 2, y + bh / 2, 5f,
                if (k == 0 && n >= 5) mjRed else mjGreen)
            line(c, x, y - bh / 2 + 2, x, y + bh / 2 - 2, Color.WHITE, 1.5f)
            k++
        }
    }

    private fun drawDots(c: Canvas, n: Int) {
        val cols = if (n <= 3) n else 3
        val rows = (n + cols - 1) / cols
        val gap = 26f
        val startX = 50f - (cols - 1) * gap / 2f
        val startY = 50f - (rows - 1) * gap / 2f
        var k = 0
        for (r in 0 until rows) for (cc in 0 until cols) {
            if (k >= n) break
            val x = startX + cc * gap; val y = startY + r * gap
            val outer = if (n == 1) Color.parseColor("#C62828") else if (k % 2 == 0) mjBlue else mjGreen
            circle(c, x, y, 10f, outer)
            circle(c, x, y, 6f, Color.WHITE)
            circle(c, x, y, 3f, outer)
            k++
        }
    }

    // ==================== 羊了个羊风格（通用图形重绘，贴近原版圆润卡片感） ====================
    private val yangBg = arrayOf(
        "#A5D6A7", "#FFF59D", "#EF9A9A", "#90CAF9", "#FFCC80", "#B0BEC5", "#CE93D8", "#80DEEA",
        "#A5D6A7", "#FFAB91", "#B0BEC5", "#FFF59D", "#90CAF9", "#CE93D8", "#A5D6A7", "#EF9A9A",
        "#80CBC4", "#FFCC80", "#B0BEC5", "#90CAF9", "#F48FB1", "#A5D6A7", "#FFAB91", "#80DEEA"
    )
    // 0白菜 1玉米 2毛线球 3铃铛 4胡萝卜 5松树 6雪糕 7手套 8袜子 9云朵 10太阳 11月亮
    // 12星星 13花朵 14石头 15书本 16水滴 17燕子 18鸡蛋 19糖果 20树桩 21刷子 22毛球团 23小熊
    private fun drawYang(c: Canvas, idx: Int) {
        rrect(c, 4f, 4f, 96f, 96f, 16f, Color.parseColor(yangBg[idx % yangBg.size]))
        when (idx) {
            0 -> { // 白菜
                ellipse(c, 30f, 45f, 70f, 82f, Color.WHITE)
                ellipse(c, 34f, 40f, 66f, 76f, Color.parseColor("#66BB6A"))
                line(c, 50f, 76f, 50f, 90f, Color.parseColor("#43A047"), 5f)
                ellipse(c, 38f, 52f, 48f, 70f, Color.parseColor("#A5D6A7"))
                ellipse(c, 52f, 52f, 62f, 70f, Color.parseColor("#A5D6A7"))
            }
            1 -> { // 玉米
                ellipse(c, 38f, 24f, 62f, 82f, Color.parseColor("#FFCA28"))
                for (r in 0..4) for (cc in 0..1)
                    circle(c, 44f + cc * 12f, 32f + r * 11f, 3f, Color.parseColor("#FFA000"))
                poly(c, floatArrayOf(38f, 40f, 24f, 70f, 38f, 66f), Color.parseColor("#66BB6A"))
                poly(c, floatArrayOf(62f, 40f, 76f, 70f, 62f, 66f), Color.parseColor("#66BB6A"))
            }
            2 -> { // 毛线球
                circle(c, 50f, 52f, 26f, Color.parseColor("#EF5350"))
                for (a in 0..5) {
                    val an = a * PI / 6
                    line(c, 50f - 24 * Math.cos(an).toFloat(), 52f - 24 * Math.sin(an).toFloat(),
                        50f + 24 * Math.cos(an).toFloat(), 52f + 24 * Math.sin(an).toFloat(), Color.parseColor("#C62828"), 2f)
                }
                line(c, 66f, 66f, 84f, 84f, Color.parseColor("#EF5350"), 3f)
            }
            3 -> { // 铃铛
                ellipse(c, 30f, 30f, 70f, 66f, Color.parseColor("#FFB300"))
                rect(c, 28f, 66f, 72f, 72f, Color.parseColor("#FFA000"))
                circle(c, 50f, 78f, 5f, Color.parseColor("#FF8F00"))
                rrect(c, 44f, 22f, 56f, 30f, 3f, Color.parseColor("#FF8F00"))
            }
            4 -> { // 胡萝卜
                poly(c, floatArrayOf(50f, 88f, 34f, 42f, 66f, 42f), Color.parseColor("#FF7043"))
                poly(c, floatArrayOf(34f, 42f, 24f, 26f, 46f, 40f), Color.parseColor("#66BB6A"))
                poly(c, floatArrayOf(50f, 40f, 50f, 20f, 62f, 36f), Color.parseColor("#43A047"))
                poly(c, floatArrayOf(50f, 40f, 58f, 22f, 64f, 38f), Color.parseColor("#66BB6A"))
            }
            5 -> { // 松树
                poly(c, floatArrayOf(50f, 14f, 26f, 50f, 74f, 50f), Color.parseColor("#43A047"))
                poly(c, floatArrayOf(50f, 34f, 20f, 72f, 80f, 72f), Color.parseColor("#66BB6A"))
                rect(c, 44f, 72f, 56f, 88f, Color.parseColor("#8D6E63"))
            }
            6 -> { // 雪糕
                circle(c, 50f, 40f, 22f, Color.parseColor("#F48FB1"))
                poly(c, floatArrayOf(32f, 52f, 68f, 52f, 50f, 88f), Color.parseColor("#FFE0B2"))
                circle(c, 42f, 34f, 4f, Color.WHITE)
            }
            7 -> { // 手套
                rrect(c, 32f, 40f, 68f, 84f, 10f, Color.parseColor("#42A5F5"))
                for (i in 0..3) rrect(c, 32f + i * 9f, 22f, 39f + i * 9f, 48f, 3f, Color.parseColor("#42A5F5"))
                rrect(c, 56f, 34f, 68f, 60f, 6f, Color.parseColor("#42A5F5"))
            }
            8 -> { // 袜子
                line(c, 38f, 24f, 38f, 62f, Color.WHITE, 14f)
                line(c, 58f, 24f, 58f, 62f, Color.WHITE, 14f)
                rrect(c, 30f, 56f, 70f, 84f, 12f, Color.WHITE)
                rect(c, 30f, 78f, 70f, 84f, Color.parseColor("#EF5350"))
            }
            9 -> { // 云朵
                circle(c, 38f, 52f, 16f, Color.WHITE)
                circle(c, 62f, 52f, 18f, Color.WHITE)
                circle(c, 50f, 42f, 18f, Color.WHITE)
                rect(c, 34f, 52f, 66f, 68f, Color.WHITE)
            }
            10 -> { // 太阳
                circle(c, 50f, 50f, 20f, Color.parseColor("#FFCA28"))
                for (a in 0..7) {
                    val an = a * PI / 4
                    line(c, 50f + 24 * Math.cos(an).toFloat(), 50f + 24 * Math.sin(an).toFloat(),
                        50f + 34 * Math.cos(an).toFloat(), 50f + 34 * Math.sin(an).toFloat(), Color.parseColor("#FFA000"), 4f)
                }
            }
            11 -> { // 月亮
                circle(c, 52f, 50f, 24f, Color.parseColor("#FFF176"))
                circle(c, 62f, 42f, 22f, Color.parseColor(yangBg[idx]))
                star(c, 30f, 30f, 6f, 3f, 4, Color.WHITE)
            }
            12 -> star(c, 50f, 50f, 30f, 13f, 5, Color.parseColor("#FFCA28"))
            13 -> { // 花朵
                for (a in 0..5) {
                    val an = a * PI / 3
                    circle(c, 50f + 18 * Math.cos(an).toFloat(), 50f + 18 * Math.sin(an).toFloat(), 11f, Color.parseColor("#F48FB1"))
                }
                circle(c, 50f, 50f, 10f, Color.parseColor("#FFCA28"))
            }
            14 -> { // 石头
                poly(c, floatArrayOf(28f, 74f, 22f, 52f, 40f, 34f, 66f, 32f, 80f, 54f, 72f, 76f), Color.parseColor("#90A4AE"))
                poly(c, floatArrayOf(40f, 34f, 66f, 32f, 56f, 48f), Color.parseColor("#B0BEC5"))
            }
            15 -> { // 书本
                rrect(c, 24f, 30f, 76f, 74f, 5f, Color.parseColor("#42A5F5"))
                rect(c, 48f, 30f, 52f, 74f, Color.WHITE)
                line(c, 30f, 42f, 44f, 42f, Color.WHITE, 2f)
                line(c, 56f, 42f, 70f, 42f, Color.WHITE, 2f)
            }
            16 -> { // 水滴
                heart(c, 50f, 46f, 24f, Color.parseColor("#4FC3F7"), up = false)
                poly(c, floatArrayOf(50f, 22f, 32f, 56f, 68f, 56f), Color.parseColor("#4FC3F7"))
            }
            17 -> { // 燕子
                line(c, 22f, 40f, 50f, 58f, Color.parseColor("#37474F"), 6f)
                line(c, 78f, 40f, 50f, 58f, Color.parseColor("#37474F"), 6f)
                ellipse(c, 44f, 54f, 58f, 70f, Color.parseColor("#263238"))
                poly(c, floatArrayOf(58f, 58f, 72f, 62f, 58f, 66f), Color.parseColor("#FFCA28"))
            }
            18 -> ellipse(c, 34f, 28f, 66f, 76f, Color.WHITE) // 鸡蛋
            19 -> { // 糖果
                ellipse(c, 34f, 38f, 66f, 66f, Color.parseColor("#F06292"))
                poly(c, floatArrayOf(34f, 42f, 18f, 34f, 22f, 56f, 34f, 54f), Color.parseColor("#EC407A"))
                poly(c, floatArrayOf(66f, 42f, 82f, 34f, 78f, 56f, 66f, 54f), Color.parseColor("#EC407A"))
            }
            20 -> { // 树桩
                ellipse(c, 30f, 34f, 70f, 62f, Color.parseColor("#FFCC80"))
                rect(c, 30f, 48f, 70f, 84f, Color.parseColor("#8D6E63"))
                ellipse(c, 30f, 78f, 70f, 84f, Color.parseColor("#6D4C41"))
                circle(c, 50f, 48f, 10f, Color.parseColor("#FFE0B2"))
            }
            21 -> { // 刷子
                rrect(c, 42f, 22f, 58f, 52f, 5f, Color.parseColor("#8D6E63"))
                rrect(c, 32f, 50f, 68f, 84f, 6f, Color.parseColor("#FFB300"))
                for (i in 0..3) line(c, 36f + i * 9f, 68f, 36f + i * 9f, 82f, Color.parseColor("#FF8F00"), 2f)
            }
            22 -> { // 毛球团
                circle(c, 50f, 52f, 24f, Color.parseColor("#BA68C8"))
                for (a in 0..7) {
                    val an = a * PI / 4
                    circle(c, 50f + 22 * Math.cos(an).toFloat(), 52f + 22 * Math.sin(an).toFloat(), 6f, Color.parseColor("#AB47BC"))
                }
            }
            23 -> { // 小熊
                circle(c, 30f, 34f, 10f, Color.parseColor("#8D6E63"))
                circle(c, 70f, 34f, 10f, Color.parseColor("#8D6E63"))
                circle(c, 50f, 52f, 24f, Color.parseColor("#A1887F"))
                ellipse(c, 40f, 52f, 60f, 68f, Color.parseColor("#FFE0B2"))
                circle(c, 42f, 48f, 3f, BLACK); circle(c, 58f, 48f, 3f, BLACK)
                circle(c, 50f, 58f, 4f, BLACK)
            }
        }
    }

    // ==================== 蔬菜水果 ====================
    private val fruitBg = arrayOf(
        "#FFCDD2", "#FFF9C4", "#E1BEE7", "#FFCCBC", "#F8BBD0", "#FFE0B2", "#DCE775", "#FFF59D",
        "#C8E6C9", "#FFAB91", "#B2DFDB", "#FFE082", "#E6EE9C", "#D7CCC8", "#FFCDD2", "#C8E6C9",
        "#B3E5FC", "#F0F4C3", "#FFCCBC", "#D1C4E9", "#C8E6C9", "#AED581", "#FFE0B2", "#F8BBD0"
    )
    // 0苹果 1香蕉 2葡萄 3西瓜 4草莓 5橘子 6梨 7桃子 8菠萝 9樱桃 10茄子 11辣椒
    // 12蘑菇 13南瓜 14黄瓜 15萝卜 16柿子 17柠檬 18猕猴桃 19火龙果 20石榴 21芒果 22椰子 23豌豆
    private fun drawFruit(c: Canvas, idx: Int) {
        rrect(c, 4f, 4f, 96f, 96f, 16f, Color.parseColor(fruitBg[idx % fruitBg.size]))
        when (idx) {
            0 -> { // 苹果
                circle(c, 38f, 52f, 20f, Color.parseColor("#E53935"))
                circle(c, 62f, 52f, 20f, Color.parseColor("#E53935"))
                ellipse(c, 38f, 44f, 62f, 74f, Color.parseColor("#E53935"))
                line(c, 50f, 36f, 52f, 24f, Color.parseColor("#6D4C41"), 4f)
                ellipse(c, 52f, 26f, 66f, 36f, Color.parseColor("#43A047"))
                circle(c, 42f, 48f, 4f, Color.parseColor("#FFCDD2"))
            }
            1 -> { // 香蕉
                val p = Path()
                p.moveTo(28f, 34f); p.quadTo(50f, 78f, 76f, 40f)
                p.quadTo(52f, 66f, 32f, 40f); p.close()
                fill.color = Color.parseColor("#FDD835"); c.drawPath(p, fill)
                line(c, 28f, 34f, 26f, 28f, Color.parseColor("#6D4C41"), 3f)
                line(c, 76f, 40f, 80f, 34f, Color.parseColor("#6D4C41"), 3f)
            }
            2 -> { // 葡萄
                val g = Color.parseColor("#7B1FA2")
                for (r in 0..2) for (cc in 0..r) {
                    circle(c, 50f + (cc - r / 2f) * 18f, 44f + r * 16f, 10f, g)
                }
                line(c, 50f, 34f, 50f, 24f, Color.parseColor("#6D4C41"), 3f)
                ellipse(c, 50f, 22f, 64f, 32f, Color.parseColor("#43A047"))
            }
            3 -> { // 西瓜
                circle(c, 50f, 52f, 28f, Color.parseColor("#43A047"))
                circle(c, 50f, 52f, 23f, Color.WHITE)
                circle(c, 50f, 52f, 19f, Color.parseColor("#EF5350"))
                for (i in 0..4) circle(c, 44f + (i % 3) * 7f, 46f + (i / 3) * 8f, 2f, BLACK)
            }
            4 -> { // 草莓
                poly(c, floatArrayOf(34f, 44f, 66f, 44f, 58f, 80f, 50f, 88f, 42f, 80f), Color.parseColor("#E53935"))
                for (i in 0..5) circle(c, 38f + (i % 3) * 12f, 54f + (i / 3) * 12f, 2f, Color.parseColor("#FFE082"))
                poly(c, floatArrayOf(34f, 44f, 30f, 34f, 46f, 42f, 50f, 32f, 54f, 42f, 70f, 34f, 66f, 44f), Color.parseColor("#43A047"))
            }
            5 -> { // 橘子
                circle(c, 50f, 54f, 26f, Color.parseColor("#FB8C00"))
                circle(c, 42f, 46f, 5f, Color.parseColor("#FFE082"))
                line(c, 50f, 30f, 50f, 22f, Color.parseColor("#6D4C41"), 3f)
                ellipse(c, 50f, 22f, 64f, 32f, Color.parseColor("#43A047"))
            }
            6 -> { // 梨
                circle(c, 50f, 62f, 22f, Color.parseColor("#C0CA33"))
                circle(c, 50f, 42f, 15f, Color.parseColor("#C0CA33"))
                line(c, 50f, 28f, 52f, 20f, Color.parseColor("#6D4C41"), 3f)
                ellipse(c, 52f, 20f, 64f, 30f, Color.parseColor("#43A047"))
            }
            7 -> { // 桃子
                circle(c, 38f, 52f, 20f, Color.parseColor("#F48FB1"))
                circle(c, 62f, 52f, 20f, Color.parseColor("#F48FB1"))
                ellipse(c, 38f, 44f, 62f, 76f, Color.parseColor("#F48FB1"))
                line(c, 50f, 68f, 50f, 84f, Color.parseColor("#EC407A"), 2f)
                ellipse(c, 50f, 24f, 66f, 38f, Color.parseColor("#43A047"))
            }
            8 -> { // 菠萝
                ellipse(c, 36f, 40f, 64f, 76f, Color.parseColor("#FDD835"))
                for (r in 0..3) for (cc in 0..2)
                    line(c, 40f + cc * 10f, 46f + r * 9f, 44f + cc * 10f, 50f + r * 9f, Color.parseColor("#F9A825"), 2f)
                for (i in 0..3) poly(c, floatArrayOf(38f + i * 8f, 38f, 42f + i * 8f, 20f, 46f + i * 8f, 38f), Color.parseColor("#43A047"))
            }
            9 -> { // 樱桃
                circle(c, 36f, 64f, 14f, Color.parseColor("#C62828"))
                circle(c, 64f, 64f, 14f, Color.parseColor("#C62828"))
                line(c, 36f, 62f, 56f, 26f, Color.parseColor("#43A047"), 3f)
                line(c, 64f, 62f, 56f, 26f, Color.parseColor("#43A047"), 3f)
            }
            10 -> { // 茄子
                ellipse(c, 40f, 40f, 66f, 84f, Color.parseColor("#6A1B9A"))
                circle(c, 53f, 44f, 6f, Color.parseColor("#4A148C"))
                poly(c, floatArrayOf(44f, 42f, 40f, 26f, 52f, 36f), Color.parseColor("#43A047"))
                poly(c, floatArrayOf(56f, 42f, 66f, 28f, 60f, 40f), Color.parseColor("#43A047"))
            }
            11 -> { // 辣椒
                val p = Path(); p.moveTo(46f, 34f); p.quadTo(74f, 46f, 54f, 84f)
                p.quadTo(60f, 52f, 42f, 40f); p.close()
                fill.color = Color.parseColor("#E53935"); c.drawPath(p, fill)
                line(c, 46f, 34f, 42f, 24f, Color.parseColor("#43A047"), 4f)
            }
            12 -> { // 蘑菇
                ellipse(c, 26f, 30f, 74f, 58f, Color.parseColor("#E53935"))
                circle(c, 38f, 42f, 5f, Color.WHITE); circle(c, 60f, 40f, 6f, Color.WHITE)
                rrect(c, 40f, 54f, 60f, 84f, 6f, Color.parseColor("#FFE0B2"))
            }
            13 -> { // 南瓜
                ellipse(c, 22f, 42f, 78f, 82f, Color.parseColor("#EF6C00"))
                for (xi in 36..64 step 14) { val x = xi.toFloat(); line(c, x, 44f, x, 80f, Color.parseColor("#E65100"), 2f) }
                line(c, 50f, 42f, 50f, 30f, Color.parseColor("#33691E"), 4f)
            }
            14 -> { // 黄瓜
                rrect(c, 34f, 28f, 66f, 84f, 16f, Color.parseColor("#43A047"))
                for (i in 0..3) circle(c, 44f + (i % 2) * 12f, 40f + i * 12f, 2f, Color.parseColor("#2E7D32"))
            }
            15 -> { // 萝卜
                poly(c, floatArrayOf(50f, 88f, 32f, 44f, 68f, 44f), Color.parseColor("#F44336"))
                poly(c, floatArrayOf(34f, 48f, 30f, 28f, 48f, 42f), Color.parseColor("#43A047"))
                poly(c, floatArrayOf(50f, 44f, 50f, 22f, 62f, 38f), Color.parseColor("#66BB6A"))
                poly(c, floatArrayOf(50f, 44f, 64f, 26f, 66f, 42f), Color.parseColor("#43A047"))
            }
            16 -> { // 柿子
                circle(c, 50f, 56f, 24f, Color.parseColor("#FF7043"))
                for (i in 0..3) poly(c, floatArrayOf(50f + (i - 2) * 11f, 36f, 50f + (i - 2) * 11f + 6f, 28f, 50f + (i - 2) * 11f + 4f, 38f), Color.parseColor("#33691E"))
            }
            17 -> { // 柠檬
                ellipse(c, 30f, 34f, 70f, 74f, Color.parseColor("#FDD835"))
                poly(c, floatArrayOf(30f, 50f, 22f, 44f, 24f, 58f), Color.parseColor("#FBC02D"))
                poly(c, floatArrayOf(70f, 50f, 78f, 44f, 76f, 58f), Color.parseColor("#FBC02D"))
            }
            18 -> { // 猕猴桃
                ellipse(c, 28f, 34f, 72f, 76f, Color.parseColor("#8D6E63"))
                ellipse(c, 34f, 40f, 66f, 70f, Color.parseColor("#7CB342"))
                circle(c, 50f, 55f, 8f, Color.WHITE)
                for (a in 0..9) { val an = a * PI / 5; circle(c, 50f + 12 * Math.cos(an).toFloat(), 55f + 12 * Math.sin(an).toFloat(), 1.5f, BLACK) }
            }
            19 -> { // 火龙果
                ellipse(c, 32f, 28f, 68f, 80f, Color.parseColor("#E91E63"))
                for (i in 0..3) poly(c, floatArrayOf(38f + i * 9f, 34f, 42f + i * 9f, 18f, 46f + i * 9f, 34f), Color.parseColor("#66BB6A"))
            }
            20 -> { // 石榴
                circle(c, 50f, 54f, 24f, Color.parseColor("#C62828"))
                poly(c, floatArrayOf(44f, 32f, 40f, 20f, 52f, 28f, 58f, 20f, 56f, 34f), Color.parseColor("#E53935"))
                circle(c, 44f, 52f, 3f, Color.parseColor("#FF8A80")); circle(c, 56f, 58f, 3f, Color.parseColor("#FF8A80"))
            }
            21 -> { // 芒果
                ellipse(c, 34f, 38f, 70f, 78f, Color.parseColor("#FFB300"))
                ellipse(c, 44f, 46f, 62f, 70f, Color.parseColor("#FFCA28"))
            }
            22 -> { // 椰子
                circle(c, 50f, 54f, 25f, Color.parseColor("#8D6E63"))
                circle(c, 42f, 48f, 4f, BLACK); circle(c, 58f, 48f, 4f, BLACK); circle(c, 50f, 62f, 4f, BLACK)
            }
            23 -> { // 豌豆
                rrect(c, 40f, 38f, 60f, 76f, 10f, Color.parseColor("#66BB6A"))
                for (i in 0..2) circle(c, 50f, 46f + i * 13f, 8f, Color.parseColor("#43A047"))
                line(c, 50f, 38f, 56f, 26f, Color.parseColor("#33691E"), 3f)
            }
        }
    }
}
