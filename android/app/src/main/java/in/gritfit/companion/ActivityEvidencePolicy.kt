package `in`.gritfit.companion

/** Interprets local model output as context only, never proof of exertion or honesty. */
object ActivityEvidencePolicy {
    data class Label(val name: String, val confidence: Float)
    data class Verdict(val status: String, val message: String, val matched: List<String>, val confidence: Float)
    private val equipment = setOf("gym", "physical fitness", "bodybuilding", "weight training", "weightlifting",
        "dumbbell", "barbell", "horizontal bar", "parallel bars", "exercise equipment", "exercise machine", "treadmill", "fitness", "gymnastics")
    private val movement = setOf("exercise", "sports", "sport", "sportswear", "stretching", "yoga", "yoga mat", "pilates", "running", "walking", "jogging")
    private val outdoors = setOf("road", "street", "path", "trail", "park", "forest", "tree", "grass", "sidewalk", "nature", "outdoor recreation", "outdoors", "track", "asphalt", "field")
    private val unrelated = setOf("food", "dish", "cuisine", "dessert", "cat", "dog", "pet", "vehicle", "car", "document", "screenshot", "television", "monitor")
    fun normalize(activity: String): String = when(activity.lowercase()) {
        "walking" -> "walk"; "running" -> "run"; else -> activity.lowercase()
    }
    fun assess(activity: String, labels: List<Label>, visibleBody: Boolean): Verdict {
        val usable = labels.filter { it.confidence.isFinite() && it.confidence in 0f..1f }
            .map { it.copy(name=it.name.trim().lowercase()) }
        fun matches(terms: Set<String>, threshold: Float) = usable.filter { it.name in terms && it.confidence >= threshold }
        val gym = matches(equipment,.62f); val action = matches(movement,.62f); val outdoor = matches(outdoors,.67f)
        val relevant = when(normalize(activity)) {
            "gym" -> gym
            "home" -> if (visibleBody) action + gym else emptyList()
            "walk", "run" -> when {
                outdoor.isEmpty() -> emptyList()
                visibleBody && action.isNotEmpty() -> action + outdoor
                else -> matches(setOf("running shoe","sneakers"),.72f)
            }
            else -> emptyList()
        }.distinctBy { it.name }
        if (relevant.isNotEmpty()) return Verdict("context_match",
            "This image has context consistent with your selected activity. It does not prove a whole workout.",
            relevant.map { it.name }.take(5),relevant.maxOf { it.confidence })
        if (!visibleBody && matches(unrelated,.8f).isNotEmpty()) return Verdict("retry",
            "This view does not show enough context for your selected activity. Try a clearer activity view.",emptyList(),0f)
        return Verdict("uncertain","The local models could not confidently match this view. Try better lighting and clearer activity context; this is not an accusation.",emptyList(),0f)
    }
}
