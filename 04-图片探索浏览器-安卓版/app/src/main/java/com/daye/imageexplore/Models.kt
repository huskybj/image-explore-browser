package com.daye.imageexplore

/** 探索到的作品页。 */
data class Artwork(
    val id: String,
    val url: String,
    val thumb: String = "",
    val count: Int = 0,
    var checked: Boolean = true
)

/** 作品里的图片。referer 带所属作品页，下载时防盗链。 */
data class PixImage(
    val url: String,
    val w: Int,
    val h: Int,
    val ext: String,
    val pageId: String,
    val referer: String,
    var checked: Boolean = true
)
