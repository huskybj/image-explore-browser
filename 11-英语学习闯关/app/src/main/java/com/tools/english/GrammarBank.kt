package com.tools.english

/** 语法知识点 + 单选题（高考常考） */
data class GrammarTopic(val title: String, val points: List<String>, val questions: List<GQ>)
data class GQ(val q: String, val opts: List<String>, val answer: Int, val explain: String)

object GrammarBank {
    val topics = listOf(
        GrammarTopic("时态与语态", listOf(
            "现在完成时：have/has + 过去分词，强调过去动作对现在的影响",
            "过去完成时：had + 过去分词，表示「过去的过去」",
            "一般现在时表将来：时间/条件状语从句用一般现在时代替将来时",
            "被动语态：be + 过去分词，be 的时态体现动作发生时间"
        ), listOf(
            GQ("By the time he arrived, the film ___ for ten minutes.",
                listOf("A. has begun", "B. had been on", "C. began", "D. was beginning"), 1,
                "by the time + 过去时，主句用过去完成时；begin 是瞬间动词，表持续用 be on。"),
            GQ("If it ___ tomorrow, we will cancel the trip.",
                listOf("A. rain", "B. rains", "C. will rain", "D. rained"), 1,
                "条件状语从句「主将从现」：主句 will，从句用一般现在时 rains。"),
            GQ("The bridge ___ now will be open next year.",
                listOf("A. built", "B. being built", "C. building", "D. to build"), 1,
                "桥是「被建」，且正在进行，用 being built 作后置定语。")
        )),
        GrammarTopic("定语从句", listOf(
            "先行词指人用 who/whom/whose，指物用 which/that",
            "关系词在从句中作宾语时可省略，作主语不可省",
            "介词 + which/whom：介词提前时不能用 that",
            "as 引导非限制性定语从句，指代整个主句，位置灵活"
        ), listOf(
            GQ("The book ___ I bought yesterday is very interesting.",
                listOf("A. who", "B. which", "C. what", "D. whom"), 1,
                "先行词 book 指物，从句缺宾语，用 which（可省略）。"),
            GQ("He is the only one of the students who ___ been to Paris.",
                listOf("A. have", "B. has", "C. are", "D. were"), 1,
                "the only one of + 复数名词，定语从句谓语与 one 一致，用单数 has。"),
            GQ("___ is known to all, the earth moves around the sun.",
                listOf("A. It", "B. As", "C. That", "D. What"), 1,
                "as 引导非限制性定语从句指代整个主句，意为「正如」。")
        )),
        GrammarTopic("名词性从句", listOf(
            "主语/宾语/表语从句用陈述语序（主+谓）",
            "whether 与 if：介词后、引导主语从句只用 whether",
            "that 无词义不作成分；what = the thing that，兼作成分",
            "同位语从句解释抽象名词内容（fact/news/idea 等）"
        ), listOf(
            GQ("___ he said at the meeting surprised everyone.",
                listOf("A. That", "B. What", "C. Which", "D. Whether"), 1,
                "从句缺 said 的宾语，用 what = the thing that。"),
            GQ("I wonder ___ he will come to the party.",
                listOf("A. that", "B. whether", "C. what", "D. which"), 1,
                " wonder 后接「是否」，用 whether/if。"),
            GQ("The news ___ our team won the game excited us.",
                listOf("A. which", "B. that", "C. what", "D. whether"), 1,
                "同位语从句解释 news 的内容，用 that，不充当成分。")
        )),
        GrammarTopic("非谓语动词", listOf(
            "doing 表主动、进行；done 表被动、完成；to do 表目的/将来",
            "独立主格结构：名词/代词 + 分词，逻辑主语与主句不同",
            "with 复合结构：with + 宾语 + 宾补（doing/done/to do）",
            "感官动词/使役动词后接 do（全过程）或 doing（正在进行）"
        ), listOf(
            GQ("___ from the top of the hill, the city looks beautiful.",
                listOf("A. Seeing", "B. Seen", "C. To see", "D. Having seen"), 1,
                "city 与 see 是被动关系「被看」，用过去分词 Seen。"),
            GQ("With the work ___, he went home.",
                listOf("A. finish", "B. finishing", "C. finished", "D. to finish"), 2,
                "work 与 finish 是被动关系且已完成，用 finished。"),
            GQ("I saw him ___ the room when I passed by.",
                listOf("A. enter", "B. to enter", "C. entered", "D. enters"), 0,
                "see sb do 表看见全过程，用原形 enter。")
        )),
        GrammarTopic("虚拟语气", listOf(
            "if 虚拟条件句：与现在相反用过去式（be 用 were）",
            "与过去相反：had + 过去分词，主句 would/could have done",
            "suggest/advise/insist 等从句用 (should) + 动词原形",
            "wish 从句：与现在相反用过去式，与过去相反用过去完成时"
        ), listOf(
            GQ("If I ___ you, I would accept the offer.",
                listOf("A. am", "B. was", "C. were", "D. be"), 2,
                "与现在事实相反的虚拟，be 动词一律用 were。"),
            GQ("The doctor suggested that he ___ smoking.",
                listOf("A. stops", "B. stopped", "C. stop", "D. will stop"), 2,
                "suggest 表「建议」，从句用 (should) + 动词原形 stop。"),
            GQ("I wish I ___ harder when I was at school.",
                listOf("A. study", "B. studied", "C. had studied", "D. would study"), 2,
                "wish 从句与过去相反，用过去完成时 had studied。")
        )),
        GrammarTopic("主谓一致与倒装", listOf(
            "and 连接并列主语通常用复数；but 连接表同一人/物用单数",
            "each/every/no + 单数名词作主语，谓语用单数",
            "否定词放句首（never/seldom/hardly）用部分倒装",
            "only + 状语放句首用部分倒装"
        ), listOf(
            GQ("Either you or he ___ to blame for the mistake.",
                listOf("A. are", "B. is", "C. were", "D. have been"), 1,
                "either...or 遵循就近原则，靠近 he 用单数 is。"),
            GQ("Never before ___ such a wonderful performance.",
                listOf("A. I have seen", "B. have I seen", "C. I saw", "D. did I saw"), 1,
                "否定词 Never 置于句首，部分倒装：have I seen。"),
            GQ("Only when he told me ___ the truth.",
                listOf("A. I knew", "B. did I know", "C. I know", "D. knew I"), 1,
                "only + 状语从句放句首，主句部分倒装 did I know。")
        )),
        GrammarTopic("情态动词与构词法", listOf(
            "must 表推测「一定」，否定推测用 can't（不用 mustn't）",
            "should have done 表「本应该做却没做」",
            "派生词：un-/in-/im- 否定， -ment/-tion 名词， -able 形容词",
            "熟词生义：address 解决、book 预订、fine 罚款、run 经营"
        ), listOf(
            GQ("He ___ be at home — his car is gone.",
                listOf("A. must", "B. can't", "C. may", "D. should"), 1,
                "车不在，否定推测「不可能在家」用 can't。"),
            GQ("You ___ me about it earlier. Now it's too late.",
                listOf("A. should tell", "B. should have told", "C. must tell", "D. could tell"), 1,
                "「本应该早告诉我（却没说）」用 should have told。"),
            GQ("The word 'unreliable' means ___.",
                listOf("A. 可靠的", "B. 不可靠的", "C. 依赖", "D. 独立"), 1,
                "un- 否定前缀 + rely + -able → 不可靠的。")
        ))
    )
}
