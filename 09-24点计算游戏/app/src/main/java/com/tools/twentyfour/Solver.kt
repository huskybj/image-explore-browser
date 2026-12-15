package com.tools.twentyfour

import kotlin.math.*

/**
 * 24点求解引擎。
 * 规则（经用户确认）：
 *  - 四张牌（点数1-10），每张恰好用一次
 *  - 运算符：+ - × ÷ ^(乘方) √开方
 *  - 乘方 a^b：指数 b 必须是"叶子牌面数字"(1-10)，结果≤10000
 *  - 开方 ᵇ√a：根指数 b 必须是"叶子牌面数字"(2-10)，被开方数>0，结果必须为整数
 *  - 去重：加减乘按交换律合并（(a+b)与(b+a)算一种），结合律通过拍平合并
 *  - 只保留结果为 24 的表达式
 */
object Solver {
    const val EPS = 1e-6
    const val MAXV = 1e5      // 中间值上限
    const val POWMAX = 1e4    // 乘方结果上限

    data class Val(
        val v: Double,
        val expr: String,
        val mask: Int,
        val leaf: Boolean,
        val leafVal: Int
    )

    private fun nearlyInt(x: Double): Boolean =
        !x.isNaN() && !x.isInfinite() && kotlin.math.abs(x - round(x)) < 1e-6

    /** 极简表达式解析：输入为全括号式，返回 (树, 下一个位置)。
     *  树：叶子=字符串；节点=OpNode(op,left,right)。 */
    private data class OpNode(val op: Char, val left: Any, val right: Any)

    private fun parse(s: String, start: Int): Pair<Any, Int> {
        var i = start
        if (s[i] != '(') {
            val sb = StringBuilder()
            while (i < s.length && s[i] !in "()+-*/^√") { sb.append(s[i]); i++ }
            return Pair(sb.toString(), i)
        }
        i++
        val (left, i2) = parse(s, i); i = i2
        val op = s[i]
        if (op == '√') {
            i++
            val (right, i3) = parse(s, i); i = i3
            if (i < s.length && s[i] == ')') i++
            return Pair(OpNode(op, left, right), i)
        }
        i++
        val (right, i4) = parse(s, i); i = i4
        if (i < s.length && s[i] == ')') i++
        return Pair(OpNode(op, left, right), i)
    }

    private fun flatten(op: Char, t: Any, acc: MutableList<Any>) {
        if (t is OpNode && t.op == op) {
            flatten(op, t.left, acc); flatten(op, t.right, acc)
        } else acc.add(t)
    }

    /** 规范化为可比较字符串：+ * 拍平后排序，其余保留顺序 */
    private fun norm(t: Any): String {
        if (t is String) return "L$t"
        val n = t as OpNode
        if (n.op == '+' || n.op == '*') {
            val items = mutableListOf<Any>()
            flatten(n.op, n, items)
            val parts = items.map { norm(it) }.sorted()
            return "(${n.op}${parts.joinToString(",")})"
        }
        return "(${n.op}${norm(n.left)}${norm(n.right)})"
    }

    private fun canon(expr: String): String {
        val (tree, _) = parse(expr, 0)
        return norm(tree)
    }

    /** 求值（判题复用，逻辑与生成一致）。抛异常表示非法运算。 */
    fun evaluate(op: Char, a: Double, b: Double): Double = when (op) {
        '+' -> a + b
        '-' -> a - b
        '*' -> a * b
        '/' -> { if (kotlin.math.abs(b) < EPS) throw ArithmeticException("div0"); a / b }
        '^' -> {
            if (!nearlyInt(b) || b < 0 || b > 10) throw IllegalArgumentException("bad exponent")
            val r = java.lang.Math.pow(a, round(b).toInt().toDouble())
            if (r.isNaN() || r.isInfinite()) throw IllegalArgumentException("bad pow")
            r
        }
        '√' -> {
            if (!nearlyInt(a) || a < 2 || a > 10) throw IllegalArgumentException("bad root")
            if (b <= 0) throw IllegalArgumentException("bad radicand")
            val r = java.lang.Math.pow(b, 1.0 / round(a).toInt())
            if (!nearlyInt(r)) throw IllegalArgumentException("irrational")
            round(r)
        }
        else -> throw IllegalArgumentException("bad op $op")
    }

    /** 求所有解法（已去重）。allowPow=false 时仅四则。 */
    fun solutions(cards: List<Int>, allowPow: Boolean): List<String> {
        val vals = cards.mapIndexed { i, c ->
            Val(c.toDouble(), c.toString(), 1 shl i, true, c)
        }.toMutableList()
        val out = LinkedHashMap<String, String>()
        rec(vals, allowPow, out)
        return out.values.toList()
    }

    private fun rec(vals: MutableList<Val>, allowPow: Boolean, out: MutableMap<String, String>) {
        if (vals.size == 1) {
            if (kotlin.math.abs(vals[0].v - 24) < EPS) {
                val e = vals[0].expr
                out.putIfAbsent(canon(e), e)
            }
            return
        }
        val n = vals.size
        for (i in 0 until n) {
            for (j in i + 1 until n) {
                val a = vals[i]; val b = vals[j]
                val rest = mutableListOf<Val>()
                for (k in 0 until n) if (k != i && k != j) rest.add(vals[k])
                for ((v, ex) in ops(a, b, allowPow)) {
                    if (v.isNaN() || v.isInfinite() || kotlin.math.abs(v) > MAXV) continue
                    val nv = Val(v, ex, a.mask or b.mask, false, 0)
                    rest.add(nv)
                    rec(rest, allowPow, out)
                    rest.removeAt(rest.size - 1)
                }
            }
        }
    }

    private fun ops(a: Val, b: Val, allowPow: Boolean): List<Pair<Double, String>> {
        val av = a.v; val bv = b.v
        val e1 = a.expr; val e2 = b.expr
        val res = mutableListOf<Pair<Double, String>>()
        val (lo, hi) = listOf(e1, e2).sorted()
        res.add(Pair(av + bv, "($lo+$hi)"))
        res.add(Pair(av - bv, "($e1-$e2)"))
        res.add(Pair(bv - av, "($e2-$e1)"))
        res.add(Pair(av * bv, "($lo*$hi)"))
        if (kotlin.math.abs(bv) > EPS) res.add(Pair(av / bv, "($e1/$e2)"))
        if (kotlin.math.abs(av) > EPS) res.add(Pair(bv / av, "($e2/$e1)"))
        if (allowPow) {
            // 乘方：指数必须是叶子牌面数字(0-10)
            if (b.leaf && bv >= 0 && bv <= 10 && nearlyInt(bv)) {
                val p = java.lang.Math.pow(av, round(bv).toInt().toDouble())
                if (!p.isNaN() && !p.isInfinite() && kotlin.math.abs(p) <= POWMAX)
                    res.add(Pair(p, "($e1^$e2)"))
            }
            if (a.leaf && av >= 0 && av <= 10 && nearlyInt(av)) {
                val p = java.lang.Math.pow(bv, round(av).toInt().toDouble())
                if (!p.isNaN() && !p.isInfinite() && kotlin.math.abs(p) <= POWMAX)
                    res.add(Pair(p, "($e2^$e1)"))
            }
            // 开方：根指数必须是叶子牌面数字(2-10)，被开方>0，结果整数
            if (b.leaf && bv >= 2 && bv <= 10 && nearlyInt(bv) && av > 0) {
                val root = round(bv).toInt()
                val r = java.lang.Math.pow(av, 1.0 / root)
                if (nearlyInt(r) && kotlin.math.abs(r) <= POWMAX)
                    res.add(Pair(round(r), "(${root}√$e1)"))
            }
            if (a.leaf && av >= 2 && av <= 10 && nearlyInt(av) && bv > 0) {
                val root = round(av).toInt()
                val r = java.lang.Math.pow(bv, 1.0 / root)
                if (nearlyInt(r) && kotlin.math.abs(r) <= POWMAX)
                    res.add(Pair(round(r), "(${root}√$e2)"))
            }
        }
        return res
    }

    /** 把内部表达式转成"正常运算符"显示：× ÷ 上标 ^ √ */
    private val SUP = mapOf('0' to '⁰','1' to '¹','2' to '²','3' to '³','4' to '⁴',
        '5' to '⁵','6' to '⁶','7' to '⁷','8' to '⁸','9' to '⁹')

    fun pretty(expr: String): String {
        val sb = StringBuilder()
        var i = 0
        while (i < expr.length) {
            val c = expr[i]
            if (c == '*') { sb.append('×'); i++ }
            else if (c == '/') { sb.append('÷'); i++ }
            else if (c == '√') {
                // 形如 (2√9)：根指数紧挨 √ 左侧已输出，直接输出 √
                sb.append('√'); i++
            }
            else if (c == '^') {
                // 指数部分转为上标，直到遇到非数字或右括号
                i++
                while (i < expr.length && expr[i].isDigit()) {
                    sb.append(SUP[expr[i]] ?: expr[i]); i++
                }
            }
            else { sb.append(c); i++ }
        }
        return sb.toString()
    }

    data class DifficultyConfig(
        val allowPow: Boolean,
        val minSolutions: Int,
        val maxSolutions: Int,
        val preferPow: Boolean   // 是否优先挑选含乘方/开方的题目
    )

    /** 难度1-9配置：低级四则解法多，中高级启用乘方开方且解法少 */
    fun difficultyConfig(level: Int): DifficultyConfig = when (level) {
        1 -> DifficultyConfig(false, 12, 999, false)
        2 -> DifficultyConfig(false, 8, 999, false)
        3 -> DifficultyConfig(false, 5, 999, false)
        4 -> DifficultyConfig(false, 2, 4, false)
        5 -> DifficultyConfig(false, 1, 1, false)
        6 -> DifficultyConfig(true, 2, 999, false)
        7 -> DifficultyConfig(true, 1, 3, false)
        8 -> DifficultyConfig(true, 1, 4, true)
        9 -> DifficultyConfig(true, 1, 2, true)
        else -> DifficultyConfig(false, 2, 999, false)
    }

    data class Puzzle(val cards: List<Int>, val solutions: List<String>)

    /** 生成一题：自动重抽直到满足难度条件（保证必定有解） */
    fun generatePuzzle(level: Int, pool: List<Int>, random: java.util.Random): Puzzle {
        val cfg = difficultyConfig(level)
        var attempt = 0
        var fallback: Puzzle? = null
        while (attempt < 20000) {
            attempt++
            val shuffled = pool.toMutableList(); shuffled.shuffle(random)
            val cards = shuffled.take(4)
            val sols = solutions(cards, cfg.allowPow)
            if (sols.isEmpty()) continue
            if (fallback == null) fallback = Puzzle(cards, sols)
            val cnt = sols.size
            if (cnt < cfg.minSolutions || cnt > cfg.maxSolutions) continue
            val hasPow = sols.any { it.contains('^') || it.contains('√') }
            if (cfg.preferPow && !hasPow) continue
            return Puzzle(cards, sols)
        }
        // 兜底：返回任一有解题目，保证游戏不卡死
        return fallback ?: run {
            val c = listOf(3, 3, 8, 8)
            Puzzle(c, solutions(c, cfg.allowPow))
        }
    }

    /** 校验玩家输入：
     *  把表达式里的 × → * ÷ → / 上标→^ 等归一后用中缀解析器解析，
     *  检查：①语法合法 ②叶子牌面数字与原牌一致(各用一次) ③结果=24 ④运算符允许
     */
    fun checkAnswer(inputRaw: String, cards: List<Int>, allowPow: Boolean): AnswerCheck {
        val input = normalizeInput(inputRaw)
        return try {
            val tokens = tokenizeInfix(input)
            val parser = InfixParser(tokens)
            val tree = parser.parseExpr()
            if (parser.pos != tokens.size) return AnswerCheck(false, "表达式格式有误")
            val leaves = mutableListOf<Int>()
            collectLeaves(tree, leaves)
            if (leaves.size != 4) return AnswerCheck(false, "必须用四个数字各一次")
            val sortedInput = leaves.sorted()
            val sortedCards = cards.sorted()
            if (sortedInput != sortedCards)
                return AnswerCheck(false, "必须用这四个数字各一次")
            val value = evalTree(tree, allowPow)
            if (kotlin.math.abs(value - 24) < EPS) AnswerCheck(true, "正确！")
            else AnswerCheck(false, "结果是 ${fmt(value)}，不是24")
        } catch (e: ArithmeticException) {
            AnswerCheck(false, "不能除以0")
        } catch (e: Exception) {
            AnswerCheck(false, "运算不合法：${e.message ?: "请检查运算符"}")
        }
    }

    /** 中缀词法切分：数字(可多位) / 运算符 / 括号 */
    private fun tokenizeInfix(s: String): List<String> {
        val tokens = mutableListOf<String>()
        var i = 0
        while (i < s.length) {
            val c = s[i]
            when {
                c.isWhitespace() -> i++
                c.isDigit() -> {
                    val sb = StringBuilder()
                    while (i < s.length && s[i].isDigit()) { sb.append(s[i]); i++ }
                    tokens.add(sb.toString())
                }
                c in "+-*/^√()" -> { tokens.add(c.toString()); i++ }
                else -> throw IllegalArgumentException("未知字符 $c")
            }
        }
        return tokens
    }

    /** 递归下降中缀解析器。
     *  expr   := term (('+'|'-') term)*
     *  term   := unary (('*'|'/') unary)*
     *  unary  := ('-')? power               // 支持一元负号
     *  power  := atom ('^' atom)?           // 乘方右结合，指数为牌面数字
     *  atom   := number | '(' expr ')' | ('√' atom)  // √ 前缀：根指数来自键盘输入 b√a，这里兼容 √a(平方)
     */
    private class InfixParser(val tokens: List<String>) {
        var pos = 0
        fun parseExpr(): Any {
            var left = parseTerm()
            while (pos < tokens.size && (tokens[pos] == "+" || tokens[pos] == "-")) {
                val op = tokens[pos++][0]
                left = OpNode(op, left, parseTerm())
            }
            return left
        }
        private fun parseTerm(): Any {
            var left = parseUnary()
            while (pos < tokens.size && (tokens[pos] == "*" || tokens[pos] == "/")) {
                val op = tokens[pos++][0]
                left = OpNode(op, left, parseUnary())
            }
            return left
        }
        private fun parseUnary(): Any {
            if (pos < tokens.size && tokens[pos] == "-") {
                pos++
                return OpNode('n', parseUnary(), "0")  // 'n' 表示取负
            }
            return parsePower()
        }
        private fun parsePower(): Any {
            val base = parseAtom()
            // 幂运算右结合
            if (pos < tokens.size && tokens[pos] == "^") {
                pos++
                val exp = parseUnary()
                return OpNode('^', base, exp)
            }
            return base
        }
        private fun parseAtom(): Any {
            if (pos >= tokens.size) throw IllegalArgumentException("表达式不完整")
            val t = tokens[pos++]
            if (t == "(") {
                val e = parseExpr()
                if (pos >= tokens.size || tokens[pos] != ")") throw IllegalArgumentException("括号不匹配")
                pos++
                return e
            }
            if (t == ")") throw IllegalArgumentException("括号不匹配")
            if (t == "√") {
                // 兼容前缀 √a（平方根），根指数 2
                return OpNode('√', "2", parseAtom())
            }
            // b√a 形式：根指数在前，√ 在中缀位置——在 term 层处理（见 parsePowerRoot）
            if (t == "*" || t == "/" || t == "+" || t == "-" || t == "^")
                throw IllegalArgumentException("运算符位置错误")
            // 数字叶子
            t.toIntOrNull() ?: throw IllegalArgumentException("非法数字 $t")
            // 中缀开方：数字 b 后紧跟 √
            if (pos < tokens.size && tokens[pos] == "√") {
                pos++
                return OpNode('√', t, parseAtom())
            }
            return t
        }
    }

    data class AnswerCheck(val ok: Boolean, val message: String)

    private fun normalizeInput(raw: String): String {
        val sb = StringBuilder()
        var i = 0
        while (i < raw.length) {
            val c = raw[i]
            when (c) {
                '×', 'x', 'X', '＊' -> sb.append('*')
                '÷', '／' -> sb.append('/')
                '－', '—' -> sb.append('-')
                '＋' -> sb.append('+')
                '（' -> sb.append('(')
                '）' -> sb.append(')')
                '＾' -> sb.append('^')
                else -> {
                    // 上标数字还原为普通数字并加 ^
                    val digit = SUP.entries.firstOrNull { it.value == c }?.key
                    if (digit != null) { sb.append('^'); sb.append(digit) }
                    else sb.append(c)
                }
            }
            i++
        }
        return sb.toString()
    }

    private fun collectLeaves(t: Any, out: MutableList<Int>) {
        if (t is String) {
            val v = t.trim().toIntOrNull() ?: throw IllegalArgumentException("非法数字 $t")
            out.add(v)
        } else {
            val n = t as OpNode
            if (n.op == 'n') { collectLeaves(n.left, out); return }  // 一元负号不产生叶子
            collectLeaves(n.left, out); collectLeaves(n.right, out)
        }
    }

    private fun evalTree(t: Any, allowPow: Boolean): Double {
        if (t is String) return t.trim().toDouble()
        val n = t as OpNode
        if (n.op == 'n') return -evalTree(n.left, allowPow)
        if ((n.op == '^' || n.op == '√') && !allowPow)
            throw IllegalArgumentException("当前难度不允许乘方/开方")
        val a = evalTree(n.left, allowPow)
        val b = evalTree(n.right, allowPow)
        return evaluate(n.op, a, b)
    }

    private fun fmt(v: Double): String =
        if (kotlin.math.abs(v - round(v)) < EPS) round(v).toInt().toString()
        else String.format("%.2f", v)
}
