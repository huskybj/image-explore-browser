# Gitee 镜像指南（国内下载加速）

GitHub 在国内访问有时慢或不稳定。照下面步骤操作，几分钟就能把仓库搬到 Gitee，国内用户下载快很多。

## 第一步：注册 Gitee 并新建仓库

1. 打开 [gitee.com](https://gitee.com)，注册/登录（免费）
2. 点右上角「+」→「新建仓库」
3. 仓库名填 `image-explore-browser`，路径会自动带出，设为**公开**
4. 勾选「使用 Readme 文件初始化仓库」，点创建

## 第二步：从 GitHub 导入（最简单）

1. 在新建仓库页面，找「导入已有仓库」入口（或仓库创建后点「导入」）
2. 填入 GitHub 仓库地址：`https://github.com/huskybj/image-explore-browser`
3. Gitee 会自动拉取源码和 README，点确认即可

> 如果导入时提示需要授权 GitHub，按提示用浏览器登录一次 GitHub 同意即可。

## 第三步：补充说明文档

导入后把本仓库的 `README.md` 内容同步过去（导入一般会自动带过去）。国内用户打开 Gitee 页面就能看到 12 款软件的介绍。

## 第四步：安装包怎么放（重要）

**注意**：Gitee 的「导入仓库」只搬源码，不会自动搬 GitHub Release 里的 12 个安装包（exe/apk）。国内用户下载安装包有三个选择：

- **方案 A（推荐）**：Gitee 仓库里放一个 `下载说明.md`，写明 GitHub Release 地址；能打开 GitHub 的用户直接下
- **方案 B**：把 12 个安装包手动上传到 Gitee 仓库的「附件」或建一个 `releases` 目录存放（单个文件最大 100MB，本合集最大 64MB，完全放得下）
- **方案 C**：上传到免费网盘，在 Gitee README 里放网盘链接

## 第五步：告诉用户

把 Gitee 仓库地址发给大家，例如：`https://gitee.com/你的用户名/image-explore-browser`
国内用户访问这个就能看介绍、下软件，速度比 GitHub 快。

## 保持同步

以后 GitHub 仓库有更新（改 README、加软件），在 Gitee 仓库点「同步」或重新导入即可。建议每月同步一次。
