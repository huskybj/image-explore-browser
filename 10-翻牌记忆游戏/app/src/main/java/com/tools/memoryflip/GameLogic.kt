package com.tools.memoryflip

import java.util.Random

/**
 * 翻牌记忆游戏的纯逻辑：发牌、配对状态、完成判定。
 * 与界面解耦，便于自检。
 */
class GameLogic(
    val n: Int,                    // 网格边长 2..10
    val libs: Collection<Int>,     // 选中的图案库
    val random: Random = Random()
) {
    val total: Int = n * n
    // 奇数网格：正中心固定主题牌，免配对
    val hasCenter: Boolean = n % 2 == 1
    val centerIndex: Int = if (hasCenter) total / 2 else -1
    // 参与配对的格子数（偶数）
    val playable: Int = if (hasCenter) total - 1 else total
    val pairs: Int = playable / 2

    // 每格图案 id；中心格为 CENTER_FACE
    val faces = IntArray(total)
    val flipped = BooleanArray(total)
    val matched = BooleanArray(total)

    // 当前翻开的待比对格子（最多2个）
    private val open = mutableListOf<Int>()
    var matchedCount = 0
        private set
    // 最近一次配对失败的两张（供界面延迟盖回）
    var lastMismatchPair: Pair<Int, Int>? = null
        private set

    companion object {
        const val CENTER_FACE = -1   // 中心主题牌标记
        const val LIB_POKE = CardArt.LIB_POKE
        const val LIB_MAHJONG = CardArt.LIB_MAHJONG
        const val LIB_YANG = CardArt.LIB_YANG
        const val LIB_FRUIT = CardArt.LIB_FRUIT

        /** 生成一局：返回 faces 数组已填好（打乱），调用方可直接用 */
        fun build(n: Int, libs: Collection<Int>, random: Random = Random()): GameLogic {
            val g = GameLogic(n, libs, random)
            g.deal()
            return g
        }
    }

    /** 发牌：从完整牌库真随机抽 pairs 种（不够才同种多对），每种2张打乱铺入非中心格 */
    private fun deal() {
        val pool = CardArt.pool(libs).toMutableList()
        require(pool.isNotEmpty()) { "至少要选一类图案" }
        // 先把整个牌库打乱，再取前 pairs 种 → 每次开局抽到的牌都不一样
        // 只有当所需对数超过牌库种类数时才循环复用（同种多对）
        pool.shuffle(random)
        val chosen = mutableListOf<Int>()
        for (i in 0 until pairs) chosen.add(pool[i % pool.size])

        val deck = mutableListOf<Int>()
        for (f in chosen) { deck.add(f); deck.add(f) }
        deck.shuffle(random)

        var di = 0
        for (i in 0 until total) {
            if (i == centerIndex) faces[i] = CENTER_FACE
            else faces[i] = deck[di++]
        }
    }

    /**
     * 翻一张牌，返回结果类型。
     * @return 0=无可操作 / 1=翻开第一张 / 2=翻开第二张(待比对) /
     *         3=配对成功 / 4=配对失败(两张需盖回) / 5=全部完成
     */
    fun flip(pos: Int): Int {
        if (pos !in 0 until total) return 0
        if (pos == centerIndex || matched[pos] || flipped[pos]) return 0
        if (open.size >= 2) return 0

        flipped[pos] = true
        open.add(pos)
        if (open.size == 1) return 1

        val a = open[0]; val b = open[1]
        open.clear()
        return if (faces[a] == faces[b]) {
            matched[a] = true; matched[b] = true
            matchedCount++
            if (matchedCount == pairs) 5 else 3
        } else {
            lastMismatchPair = Pair(a, b)
            4   // 调用方延迟把 a、b 盖回
        }
    }

    /** 配对失败后把两张盖回 */
    fun hideBack(a: Int, b: Int) {
        flipped[a] = false; flipped[b] = false
    }

    fun isDone(): Boolean = matchedCount == pairs
}
