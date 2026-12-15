package com.tools.schultegrid

import android.graphics.PointF
import java.util.Random
import kotlin.math.abs
import kotlin.math.ceil
import kotlin.math.cos
import kotlin.math.hypot
import kotlin.math.min
import kotlin.math.pow
import kotlin.math.sin
import kotlin.math.sqrt

/**
 * 几何算法：随机递归二分切割（BSP）生成无缝铺满正方形的多边形。
 *
 * 两个独立参数：
 * - sizeVar（第二项·块的大小）：控制切点偏移幅度。0=居中切→大小均匀；1=偏移大→大小悬殊。
 * - shapeVar（第三项·形状多样度）：控制切割角度是否随机。0=只横/竖→全是四边形；1=任意角度→三角形/梯形/多边形混搭。
 *
 * 关键：每一刀都是把同一块用一条直线切成互补的两半，所以无论两个参数怎么组合，
 * 所有块始终严丝合缝铺满正方形，不重叠、不留缝。没有圆形/星形内嵌。
 */
object Geometry {

    /** 半平面裁剪：保留满足 a*x + b*y <= c 的部分（Sutherland-Hodgman） */
    fun clipHalfPlane(poly: List<PointF>, a: Float, b: Float, c: Float): List<PointF> {
        if (poly.isEmpty()) return emptyList()
        val out = mutableListOf<PointF>()
        val n = poly.size
        for (i in 0 until n) {
            val cur = poly[i]
            val nxt = poly[(i + 1) % n]
            val dCur = a * cur.x + b * cur.y - c
            val dNxt = a * nxt.x + b * nxt.y - c
            val curIn = dCur <= 1e-6f
            val nxtIn = dNxt <= 1e-6f
            if (curIn) out.add(cur)
            if (curIn != nxtIn) {
                val t = dCur / (dCur - dNxt)
                out.add(PointF(cur.x + t * (nxt.x - cur.x), cur.y + t * (nxt.y - cur.y)))
            }
        }
        return out
    }

    /** 多边形面积（绝对值） */
    fun area(poly: List<PointF>): Float {
        if (poly.size < 3) return 0f
        var s = 0.0
        for (i in poly.indices) {
            val p = poly[i]
            val q = poly[(i + 1) % poly.size]
            s += p.x * q.y - q.x * p.y
        }
        return abs(s).toFloat() / 2f
    }

    /** 规整等分网格：第二项和第三项都在最左时的经典舒尔特方格 */
    private fun gridCells(n: Int, size: Float): List<List<PointF>> {
        val cols = ceil(sqrt(n.toDouble())).toInt().coerceAtLeast(1)
        val rows = ceil(n.toDouble() / cols).toInt().coerceAtLeast(1)
        val cells = mutableListOf<List<PointF>>()
        for (r in 0 until rows) {
            val cnt = minOf(cols, n - r * cols)
            if (cnt <= 0) break
            // 每行按本行块数平分整行宽度，最后一行不满时也能铺满，不留空
            val cw = size / cnt
            val ch = size / rows
            for (c in 0 until cnt) {
                val x0 = c * cw; val x1 = x0 + cw
                val y0 = r * ch; val y1 = y0 + ch
                cells.add(listOf(PointF(x0, y0), PointF(x1, y0), PointF(x1, y1), PointF(x0, y1)))
            }
        }
        return cells
    }

    /**
     * 随机递归二分切割：从一个正方形反复切出 n 块，铺满无缝。
     * @param sizeVar 第二项：切点偏移幅度（大小差异），0~1
     * @param shapeVar 第三项：斜切概率（形状多样性），0~1
     */
    fun randomSplitCells(
        n: Int, sizeVar: Float, shapeVar: Float, size: Float, rng: Random
    ): List<List<PointF>> {
        if (sizeVar <= 0f && shapeVar <= 0f) return gridCells(n, size)

        val square = listOf(
            PointF(0f, 0f), PointF(size, 0f), PointF(size, size), PointF(0f, size)
        )
        val cells = mutableListOf(square)
        val minArea = size * size / n * 0.10f
        var guard = 0
        val maxGuard = n * 60
        while (cells.size < n && guard < maxGuard) {
            guard++
            // 轻度偏好大块：权重 = 面积^0.35（避免个别块过大）
            val weights = cells.map { area(it).toDouble().pow(0.35) }
            val idx = weightedPick(weights, rng)
            val poly = cells[idx]
            if (area(poly) < minArea * 2.3f) continue

            // 块的重心与特征尺寸
            var sx = 0f; var sy = 0f
            for (p in poly) { sx += p.x; sy += p.y }
            val cx = sx / poly.size
            val cy = sy / poly.size
            val span = sqrt(area(poly))

            // 第三项：斜切概率。shapeVar=0 只横/竖（四边形），=1 任意角度（三角形/多边形）
            val theta = if (rng.nextFloat() < shapeVar) {
                rng.nextFloat() * 2f * Math.PI.toFloat()
            } else {
                if (rng.nextFloat() < 0.5f) 0f else Math.PI.toFloat() / 2f
            }
            val a = cos(theta)
            val b = sin(theta)

            // 第二项：切点偏移幅度。sizeVar=0 过重心（均匀），=1 偏移大（大小悬殊）
            val off = (rng.nextFloat() * 2f - 1f) * span * 0.30f * sizeVar
            val c = a * cx + b * cy + off

            val p1 = clipHalfPlane(poly, a, b, c)
            val p2 = clipHalfPlane(poly, -a, -b, -c)
            if (p1.size >= 3 && p2.size >= 3 && area(p1) >= minArea && area(p2) >= minArea) {
                cells[idx] = p1
                cells.add(p2)
            }
        }
        return cells
    }

    private fun weightedPick(weights: List<Double>, rng: Random): Int {
        var total = 0.0
        for (w in weights) total += w
        if (total <= 0.0) return rng.nextInt(weights.size)
        var r = rng.nextDouble() * total
        for (i in weights.indices) {
            r -= weights[i]
            if (r <= 0.0) return i
        }
        return weights.size - 1
    }

    /** 多边形面积质心（数字居中点） */
    fun centroid(poly: List<PointF>): PointF {
        if (poly.isEmpty()) return PointF(0f, 0f)
        if (poly.size < 3) return poly[0]
        var a = 0.0
        var cx = 0.0
        var cy = 0.0
        for (i in poly.indices) {
            val p = poly[i]
            val q = poly[(i + 1) % poly.size]
            val cross = p.x * q.y - q.x * p.y
            a += cross
            cx += (p.x + q.x) * cross
            cy += (p.y + q.y) * cross
        }
        a *= 0.5
        if (abs(a) < 1e-6) return poly[0]
        return PointF((cx / (6 * a)).toFloat(), (cy / (6 * a)).toFloat())
    }

    /** 点到线段的最短距离 */
    private fun pointSegDist(p: PointF, a: PointF, b: PointF): Float {
        val dx = b.x - a.x
        val dy = b.y - a.y
        val l2 = dx * dx + dy * dy
        if (l2 < 1e-9f) return hypot(p.x - a.x, p.y - a.y)
        var t = ((p.x - a.x) * dx + (p.y - a.y) * dy) / l2
        t = t.coerceIn(0f, 1f)
        return hypot(p.x - (a.x + t * dx), p.y - (a.y + t * dy))
    }

    /** 质心到各边的最小距离（内切半径），用于数字字号自适应 */
    fun inscribedRadius(poly: List<PointF>, c: PointF): Float {
        var r = Float.MAX_VALUE
        for (i in poly.indices) {
            r = min(r, pointSegDist(c, poly[i], poly[(i + 1) % poly.size]))
        }
        return if (r == Float.MAX_VALUE || r <= 0f) 20f else r
    }

    /** 射线法：点是否在多边形内 */
    fun pointInPolygon(x: Float, y: Float, poly: List<PointF>): Boolean {
        var inside = false
        var j = poly.size - 1
        for (i in poly.indices) {
            val pi = poly[i]
            val pj = poly[j]
            if (((pi.y > y) != (pj.y > y)) &&
                (x < (pj.x - pi.x) * (y - pi.y) / (pj.y - pi.y) + pi.x)
            ) inside = !inside
            j = i
        }
        return inside
    }
}
