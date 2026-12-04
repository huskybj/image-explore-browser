plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

android {
    namespace = "com.daye.imageexplore"
    compileSdk = 34

    defaultConfig {
        applicationId = "com.daye.imageexplore"
        minSdk = 26
        targetSdk = 34
        versionCode = 1
        versionName = "1.0"
    }

    signingConfigs {
        create("release") {
            storeFile = file("image-explore.jks")
            storePassword = "CHANGE_ME"
            keyAlias = "imageexplore"
            keyPassword = "CHANGE_ME"
        }
    }

    buildTypes {
        release {
            isMinifyEnabled = false
            signingConfig = signingConfigs.getByName("release")
        }
    }

    lint {
        checkReleaseBuilds = false
        abortOnError = false
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    kotlinOptions {
        jvmTarget = "17"
    }

    packaging {
        resources {
            excludes += "/META-INF/{AL2.0,LGPL2.1}"
        }
    }
}

dependencies {
    // 不引入任何第三方运行时依赖：全部用 Android 框架 + org.json，
    // 复用本机已缓存的 Gradle 插件即可构建，避免联网下载失败。
}
