package `in`.gritfit.companion

import android.content.Context
import androidx.health.connect.client.HealthConnectClient
import androidx.health.connect.client.permission.HealthPermission
import androidx.health.connect.client.records.ExerciseSessionRecord
import androidx.health.connect.client.records.metadata.Metadata
import androidx.health.connect.client.request.ReadRecordsRequest
import androidx.health.connect.client.time.TimeRangeFilter
import org.json.JSONObject
import java.time.Duration
import java.time.Instant
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock

class CompanionSync(private val context: Context) {
    companion object { private val syncLock = Mutex() }
    suspend fun run(includeHealth: Boolean): String = syncLock.withLock { sync(includeHealth) }

    private suspend fun sync(includeHealth: Boolean): String {
        val secrets = DeviceSecrets(context)
        val local=WorkspaceMode.local(context)
        require(local || secrets.token().isNotEmpty()) { "Pair with your Gritfit server first." }
        val api = GritfitApi(secrets,context); val state = api.request("/api/device/windows")
        val windows = state.getJSONArray("windows"); val now = Instant.now()
        var sent = 0; var skipped = 0
        val health = if (includeHealth && !local && HealthConnectClient.getSdkStatus(context) == HealthConnectClient.SDK_AVAILABLE) HealthConnectClient.getOrCreate(context) else null
        val permissions = health?.permissionController?.getGrantedPermissions() ?: emptySet()
        val canRead = HealthPermission.getReadPermission(ExerciseSessionRecord::class) in permissions
        for (i in 0 until windows.length()) {
            val window = windows.getJSONObject(i)
            if (window.getString("state") in setOf("completed", "cancelled", "protected_rest", "rest", "allowed_skip", "skipped", "rescheduled") || window.optBoolean("rest_exempt") || window.optBoolean("protected_rest")) continue
            val id = window.getString("id"); val start = Instant.parse(window.getString("opens_at"))
            val end = Instant.parse(window.getString("closes_at")); val grace = Instant.parse(window.optString("response_deadline",window.optString("grace_deadline",window.getString("closes_at"))))
            if (start > now) continue
            if (!UsageCollector.hasPermission(context)) secrets.stopObserving()
            if (!secrets.usageSynced(id) && now >= end && now < grace && state.optBoolean("usage_consent") && UsageCollector.hasPermission(context)) {
                val observed = secrets.observedSince()
                if (observed > 0 && Instant.ofEpochMilli(observed) <= start) {
                    val report = UsageCollector.report(context, start, end)
                    if (report.coverageComplete) {
                        api.request("/api/device/sync", JSONObject().put("event_id", "usage-$id").put("type", "usage").put("window_id", id)
                            .put("starts_at", start.toString()).put("ends_at", end.toString()).put("observed_since", Instant.ofEpochMilli(observed).toString())
                            .put("coverage_complete", true).put("minutes", report.minutes))
                        secrets.markUsageSynced(id)
                        sent++
                    } else skipped++
                } else skipped++ // Never declare a partial observation as full coverage.
            }
            if (health != null && canRead && now < grace) {
                var page: String? = null
                do {
                    val response = health.readRecords(ReadRecordsRequest(ExerciseSessionRecord::class, TimeRangeFilter.between(start, now), pageToken = page))
                    val record = response.records.firstOrNull {
                        it.startTime >= start && it.endTime <= grace && it.endTime <= now &&
                        Duration.between(it.startTime, it.endTime).toMinutes() >= state.getLong("duration_minutes") &&
                        !secrets.workoutSynced(it.metadata.id) &&
                        it.metadata.recordingMethod != Metadata.RECORDING_METHOD_MANUAL_ENTRY
                    }
                    if (record != null) {
                        api.request("/api/device/sync", JSONObject().put("event_id", "workout-${record.metadata.id}").put("type", "workout")
                            .put("window_id", id).put("record_id", record.metadata.id).put("starts_at", record.startTime.toString())
                            .put("ends_at", record.endTime.toString()).put("manual", false))
                        secrets.markWorkoutSynced(record.metadata.id)
                        sent++; break
                    }
                    page = response.pageToken
                } while (page != null)
            }
        }
        return "$sent reports synced. $skipped partial windows skipped. ${if (local) "Photo check-ins determine activity-context completion on this phone." else if (includeHealth && !canRead) "Health Connect permission unavailable." else ""}"
    }
}
