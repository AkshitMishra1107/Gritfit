plugins { id("com.android.application"); id("org.jetbrains.kotlin.android"); id("com.chaquo.python") }

// Public deployment origin only. Provider credentials must never enter an APK.
val coachProxyUrl = providers.gradleProperty("gritfitCoachProxyUrl").orNull.orEmpty().trim().removeSuffix("/")
require(coachProxyUrl.isEmpty() || coachProxyUrl.matches(Regex("https://[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\\.workers\\.dev"))) {
    "gritfitCoachProxyUrl must be an HTTPS worker.account.workers.dev origin without a path, port or credentials."
}
val bundledPython = layout.buildDirectory.dir("generated/gritfit/python")
val bundledAssets = layout.buildDirectory.dir("generated/gritfit/assets")
val bundleGritfitPython by tasks.registering(Sync::class) {
    from("../../backend") {
        include("__init__.py", "domain.py", "local_coach.py", "insights.py", "outcomes.py", "config.py", "offline_api.py", "commitment_v4.py", "routines_v8.py")
        into("backend")
    }
    into(bundledPython)
}
val bundleGritfitAssets by tasks.registering(Exec::class) {
    inputs.dir("../../web")
    inputs.files("../../scripts/android-ui/build.mjs", "../../scripts/android-ui/package-lock.json")
    outputs.dir(bundledAssets)
    commandLine("node", "../../scripts/android-ui/build.mjs", bundledAssets.get().asFile.absolutePath)
}
chaquopy {
    defaultConfig {
        version = "3.11"
        pip { install("tzdata>=2024.1") }
    }
    sourceSets.getByName("main") { srcDir(bundledPython) }
}
tasks.configureEach {
    if (name.endsWith("PythonSources")) dependsOn(bundleGritfitPython)
    if (name.matches(Regex("merge.*Assets")) || name.contains("lint", ignoreCase=true)) dependsOn(bundleGritfitAssets)
}
android {
    namespace = "in.gritfit.companion"
    compileSdk = 36
    defaultConfig {
        applicationId = "in.gritfit.companion"
        minSdk = 28
        targetSdk = 35
        versionCode = 11
        versionName = "0.10.0"
        buildConfigField("String", "COACH_PROXY_URL", "\"$coachProxyUrl\"")
        ndk { abiFilters += if (providers.gradleProperty("gritfitEmulator").orNull == "true") listOf("x86_64") else listOf("arm64-v8a", "armeabi-v7a") }
        testInstrumentationRunner = "androidx.test.runner.AndroidJUnitRunner"
    }
    sourceSets.getByName("main").assets.srcDir(bundledAssets)
    buildFeatures { buildConfig = true }
    androidResources { noCompress += "tflite" }
    compileOptions { sourceCompatibility = JavaVersion.VERSION_17; targetCompatibility = JavaVersion.VERSION_17 }
    kotlinOptions { jvmTarget = "17" }
}
dependencies {
    testImplementation("junit:junit:4.13.2")
    androidTestImplementation("junit:junit:4.13.2")
    androidTestImplementation("androidx.test:runner:1.6.2")
    androidTestImplementation("androidx.test.ext:junit:1.2.1")
    implementation("androidx.activity:activity-ktx:1.10.1")
    implementation("androidx.webkit:webkit:1.12.1")
    implementation("androidx.core:core-ktx:1.15.0")
    implementation("androidx.lifecycle:lifecycle-runtime-ktx:2.8.7")
    implementation("androidx.health.connect:connect-client:1.1.0")
    implementation("androidx.work:work-runtime-ktx:2.10.0")
    implementation("org.jetbrains.kotlinx:kotlinx-coroutines-android:1.9.0")
    implementation("androidx.camera:camera-camera2:1.4.2")
    implementation("androidx.camera:camera-lifecycle:1.4.2")
    implementation("androidx.camera:camera-view:1.4.2")
    implementation("com.google.guava:guava:33.4.8-android")
    implementation("com.google.mlkit:image-labeling:17.0.9")
    implementation("com.google.mlkit:image-labeling-custom:17.0.3")
    implementation("com.google.mlkit:pose-detection:18.0.0-beta5")
}
