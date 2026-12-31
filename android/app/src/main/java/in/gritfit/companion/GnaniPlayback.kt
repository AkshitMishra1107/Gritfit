package `in`.gritfit.companion

import android.content.Context
import android.media.AudioAttributes
import android.media.AudioFocusRequest
import android.media.AudioFormat
import android.media.AudioManager
import android.media.AudioTrack
import android.os.Handler
import android.os.Looper
import org.json.JSONObject

/** Private memory-only audio. Playback-head measurements drive levels; buffers are wiped. */
internal class GnaniPlayback(context:Context,private val event:(JSONObject)->Unit) {
    private val handler=Handler(Looper.getMainLooper())
    private val audio=context.getSystemService(AudioManager::class.java)
    private var track:AudioTrack?=null
    private var pcm:GnaniAudio.Pcm?=null
    private var allowed:()->Boolean={true}
    private val attributes=AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_ASSISTANCE_ACCESSIBILITY).setContentType(AudioAttributes.CONTENT_TYPE_SPEECH).build()
    private val focus=AudioFocusRequest.Builder(AudioManager.AUDIOFOCUS_GAIN_TRANSIENT_MAY_DUCK).setAudioAttributes(attributes)
        .setOnAudioFocusChangeListener({ if(it<0)stop() },handler).build()
    private val tick=object:Runnable {
        override fun run() {
            val player=track ?: return;val data=pcm ?: return
            if(!runCatching { allowed() }.getOrDefault(false)){stop();return}
            val frame=runCatching { player.playbackHeadPosition }.getOrDefault(data.frames)
            if(frame>=data.frames){stop();return}
            event(JSONObject().put("source","tts").put("provider","gnani").put("status","speech_level").put("level",data.level(frame)).put("alignment","playback_pcm"))
            handler.postDelayed(this,80)
        }
    }
    fun play(data:GnaniAudio.Pcm,mayPlay:()->Boolean={true}) {
        check(Looper.myLooper()==Looper.getMainLooper())
        stop()
        try {
            allowed=mayPlay
            check(allowed()){"Speaking is paused by your phone privacy settings."}
            check(audio.requestAudioFocus(focus)==AudioManager.AUDIOFOCUS_REQUEST_GRANTED){"Another app is using audio. Try speaking again when it finishes."}
            val player=AudioTrack.Builder().setAudioAttributes(attributes).setAudioFormat(AudioFormat.Builder().setEncoding(AudioFormat.ENCODING_PCM_16BIT)
                .setSampleRate(data.sampleRate).setChannelMask(if(data.channels==1)AudioFormat.CHANNEL_OUT_MONO else AudioFormat.CHANNEL_OUT_STEREO).build())
                .setTransferMode(AudioTrack.MODE_STATIC).setBufferSizeInBytes(data.samples.size).build()
            track=player;pcm=data
            // A new MODE_STATIC track has no data yet. The first successful write
            // transitions STATE_NO_STATIC_DATA to STATE_INITIALIZED.
            check(player.state!=AudioTrack.STATE_UNINITIALIZED){"This phone could not initialize the Gnani audio."}
            val written=player.write(data.samples,0,data.samples.size)
            check(written==data.samples.size && player.state==AudioTrack.STATE_INITIALIZED){"This phone could not prepare the Gnani audio."}
            player.play()
            event(JSONObject().put("source","tts").put("provider","gnani").put("status","speaking"))
            handler.post(tick)
        } catch(e:Exception) { data.wipe();stop();throw e }
    }
    fun stop() {
        val active=track!=null || pcm!=null
        handler.removeCallbacks(tick)
        track?.let { runCatching { it.pause() };runCatching { it.flush() };runCatching { it.release() } };track=null
        pcm?.wipe();pcm=null;audio.abandonAudioFocusRequest(focus)
        allowed={true}
        if(active)event(JSONObject().put("source","tts").put("provider","gnani").put("status","speech_done").put("level",0))
    }
}
