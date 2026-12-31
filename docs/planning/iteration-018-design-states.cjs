// Screen definitions for the editable Figma review. These are sample journeys, not app logic.
module.exports = function reviseDesign(review, addInteraction, photo) {
  const {nodes, screens, chapterDefinitions, S, phone, area, box, frame, cta, txt, sys, row, glyph, picture} = review;
  function screen(key, name, back) {
    const p = screens[key] ? nodes.get(screens[key]) : phone(key, name, 0, 0);
    for (const child of [...p.children]) child.remove();
    p.name = name;
    sys(p, back);
    return p;
  }
  function title(p, text, detail, y = 103) {
    txt(p, text, 22, y, 346, 44, S.ink, 'head', 46, 'LEFT', -1.5);
    txt(p, detail, 23, y + 46 * text.split('\n').length + 12, 342, 15, S.muted, 'body', 21);
  }
  function panel(p, name, detail, y, h = 80) {
    const card = frame(p, name, 22, y, 346, h, S.white, 14);
    txt(card, name, 14, 11, 316, 15, S.ink, 'strong', 20);
    txt(card, detail, 14, 36, 316, 14, S.muted, 'body', 20);
    return card;
  }
  function actions(p, label, to, secondary, other) {
    cta(p, label, 22, secondary ? 696 : 755, 346, to);
    if (secondary) cta(p, secondary, 22, 758, 346, other, 'quiet', 49);
  }

  const profile = screen('profile', 'Setup · Name and first weekly plan', 'welcome');
  title(profile, 'Make it\nweekly.', 'Start with a routine you already do.');
  panel(profile, 'First name', 'Alex', 234, 64);
  const art = frame(profile, 'Strength photo', 22, 316, 346, 179, S.midDark, 17);
  photo(art, 'gym', 0, 0, 346, 179, 0, .58, 'editorial');
  const caption = frame(art, 'Preset', 12, 125, 240, 40, S.ink, 10);
  txt(caption, 'Strength · Mon, Wed, Fri', 12, 10, 224, 15, S.white, 'strong', 20);
  cta(profile, 'Use this weekly preset', 22, 513, 346, 'confirm');
  cta(profile, 'Tell us your usual week', 22, 577, 346, 'describe', 'quiet');
  cta(profile, 'Choose days myself', 22, 641, 346, 'pick', 'quiet');
  txt(profile, 'Start personal. You can add a friend pledge later.', 24, 721, 341, 14, S.muted, 'body', 20);

  const describe = screen('describe', 'Setup · Describe a repeating week', 'profile');
  title(describe, 'Tell us your\nusual week', 'Say it or type it. We’ll turn it into a weekly draft.');
  panel(describe, 'Your words', 'Gym Monday, Wednesday and Friday at half past five. I also walk three times a week.', 257, 112);
  row(describe, 'Speak my week', 'Use the microphone when you choose', 386, 'describe-listening');
  row(describe, 'Choose days myself', 'Use the same weekly planner', 460, 'pick');
  actions(describe, 'Make a weekly draft', 'describe-clarify');

  const mic = screen('describe-listening', 'Setup · Speak, review or type the week', 'describe');
  title(mic, 'Say your\nusual week', 'Start the mic when you’re ready. You can edit the words before reviewing the draft.');
  panel(mic, 'Example transcript', 'Gym Monday, Wednesday and Friday at half past five. I also walk three times a week.', 274, 112);
  actions(mic, 'Use these words', 'describe-clarify', 'Type instead', 'describe');

  const clarify = screen('describe-clarify', 'Setup · Confirm the missing AM or PM', 'describe');
  title(clarify, 'Half past five\nwhen?', 'Choose morning or evening for your three strength sessions.');
  cta(clarify, '5:30 am · Morning', 22, 280, 346, 'describe-draft-am', 'quiet');
  cta(clarify, '5:30 pm · Evening', 22, 345, 346, 'describe-draft');
  panel(clarify, 'Also understood', 'Walk three times a week, whenever it fits.', 437);
  actions(clarify, 'Edit my words', 'describe');

  function calendar(key, time, source, withWalk) {
    const p = screen(key, 'Setup · Review repeating week · ' + time, source);
    title(p, 'Your weekly\nplan', 'Review the repeating days and time before saving.');
    const days = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];
    for (const [i, day] of days.entries()) {
      const selected = [0, 2, 4].includes(i);
      const cell = area(p, day, 22 + i * 50, 254, 46, 52, selected ? 'repeat' : null);
      box(cell, 'Day surface', 0, 0, 46, 52, selected ? S.tint : S.ash, 10, selected ? S.orangeDark : null);
      txt(cell, day, 0, 16, 46, 12, S.ink, 'strong', 17, 'CENTER');
    }
    row(p, 'Strength · Mon, Wed, Fri', time + ' · Repeats every week', 334, 'repeat');
    row(p, 'Duration', withWalk ? 'Optional · Set it when you know' : '60 minutes · Edit if you need to', 405, 'repeat');
    if (withWalk) row(p, 'Walk · 3 times a week', 'Flexible · No time blocks on the calendar', 478, 'flexible');
    panel(p, 'Personal tracking', 'Your week repeats until you change it. Add a pledge later if you want.', 571, 93);
    actions(p, 'Save repeating week', key === 'describe-draft-am' ? 'plan-saved-am' : withWalk ? 'plan-saved-pm' : 'today-first', 'Edit days or time', 'repeat');
  }
  calendar('confirm', '5:30 pm', 'profile', false);
  calendar('describe-draft', '5:30 pm', 'describe-clarify', true);
  calendar('describe-draft-am', '5:30 am', 'describe-clarify', true);
  for (const [key, time, back] of [['plan-saved-am', '5:30 am', 'describe-draft-am'], ['plan-saved-pm', '5:30 pm', 'describe-draft']]) {
    const p = screen(key, 'Planner · Your saved week · ' + time, back);
    title(p, 'Your schedule', 'Repeats each week · Personal');
    for (const [i, weekday] of ['Monday', 'Wednesday', 'Friday'].entries()) {
      row(p, weekday + ' · ' + time, 'Strength', 241 + i * 69, 'repeat');
    }
    panel(p, 'Flexible goal', 'Walk three times each week.', 476);
    actions(p, 'View this month', key + '-month', 'Edit repeating week', 'repeat');

    const month = screen(key + '-month', 'Planner · Your saved month · ' + time, key);
    title(month, 'May 2025', 'Every strength session repeats on Monday, Wednesday and Friday.');
    for (const [i, day] of ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'].entries()) {
      txt(month, day, 22 + i * 50, 220, 46, 11, S.muted, 'strong', 16, 'CENTER');
    }
    const agenda = frame(month, 'All repeating dates', 22, 496, 346, 223, null);
    agenda.scrollDirection = 'VERTICAL';
    let nextRow = 0;
    for (let date = 1; date <= 31; date++) {
      const position = date + 2;
      const scheduled = [0, 2, 4].includes(position % 7);
      const x = 22 + position % 7 * 50;
      const y = 245 + Math.floor(position / 7) * 43;
      box(month, 'May ' + date + (scheduled ? ' · Strength at ' + time : ''), x, y, 46, 37, scheduled ? S.tint : S.ash, 9);
      txt(month, String(date), x, y + 9, 46, 13, S.ink, 'strong', 18, 'CENTER');
      if (scheduled) {
        txt(agenda, 'May ' + date + ' · Strength', 1, nextRow * 39 + 4, 225, 14, S.ink, 'strong', 20);
        txt(agenda, time, 229, nextRow * 39 + 4, 111, 14, S.muted, 'body', 20, 'RIGHT');
        nextRow++;
      }
    }
    actions(month, 'Back to repeating week', key);
  }
  chapterDefinitions[0][1].splice(3, 0, 'describe-listening', 'describe-clarify', 'describe-draft', 'describe-draft-am', 'plan-saved-am', 'plan-saved-pm', 'plan-saved-am-month', 'plan-saved-pm-month');

  // The live viewfinder is deliberately blank in the wireframe until the camera opens.
  for (const [key, finish] of [['camera-start', false], ['camera-end', true]]) {
    const p = screen(key, finish ? 'Evidence · Finish camera' : 'Evidence · Start camera', finish ? 'in-session' : 'session-pledged');
    title(p, finish ? 'Finish photo' : 'Start photo', 'Show the workout setting clearly.');
    const view = frame(p, 'Live camera viewfinder placeholder', 22, 240, 346, 383, S.ink, 19);
    box(view, 'Viewfinder frame', 28, 55, 290, 246, null, 12, S.faint);
    txt(view, 'Live camera', 28, 160, 290, 17, S.white, 'strong', 23, 'CENTER');
    txt(p, 'Camera only · The photo is removed after the check.', 23, 648, 341, 13, S.muted, 'body', 18);
    actions(p, 'Capture photo', finish ? 'success' : 'in-session');
  }

  function coach(key, state) {
    const p = screen(key, 'Bumi · ' + state, 'today');
    title(p, 'Bumi', 'Your conversation');
    picture(p, 'bumi', 141, 203, 108, 108);
    const wave = {Ready:[3,5,7,4,6,3,5], Listening:[6,17,22,12,27,16,8], 'Check transcript':[3,5,6,4,6,5,3], Speaking:[7,19,27,34,24,15,8], 'Voice unavailable':[3,3,3,3,3,3,3]}[state];
    wave.forEach((h,i) => box(p, state + ' wave', 146 + i * 15, 321 - h / 2, 7, h, state === 'Voice unavailable' ? S.faint : S.orange, 3));
    txt(p, state, 22, 347, 346, 15, S.ink, 'strong', 21, 'CENTER');
    panel(p, 'Earlier · Alex', 'I missed Wednesday’s gym session.', 391, 70);
    panel(p, state === 'Check transcript' ? 'Transcript · Tap to edit' : 'Bumi', state === 'Check transcript' ? 'Work ran late. Can I move it to tomorrow?' : state === 'Speaking' ? 'Work ran late. Would tomorrow evening be easier?' : state === 'Voice unavailable' ? 'You can keep chatting by text.' : 'What made Wednesday difficult?', 471, 91);
    if (state === 'Check transcript') cta(p, 'Edit transcript', 22, 605, 346, 'transcript-correct', 'quiet', 48);
    if (state === 'Ready' || state === 'Voice unavailable') cta(p, 'Type a message', 22, 609, 346, 'transcript-correct', 'quiet', 48);
    if (state === 'Speaking') cta(p, 'Review a new time', 22, 606, 346, 'move', 'quiet', 48);
    const next = state === 'Ready' ? ['Speak', 'listening', 'Voice unavailable', 'offline'] : state === 'Listening' ? ['Stop recording', 'transcript', 'Cancel', 'coach'] : state === 'Check transcript' ? ['Send message', 'coach-speaking', 'Record again', 'listening'] : state === 'Speaking' ? ['Stop speaking', 'coach', 'Read reply', 'coach'] : ['Back to chat', 'coach', 'Check-in example', 'recover'];
    actions(p, ...next);
  }
  coach('coach', 'Ready'); coach('listening', 'Listening'); coach('transcript', 'Check transcript');
  coach('coach-speaking', 'Speaking'); coach('offline', 'Voice unavailable');
  const edit = screen('transcript-correct', 'Bumi · Correct or type a message', 'transcript');
  title(edit, 'Your message', 'Check the wording before sending it to Bumi.');
  panel(edit, 'Example text', 'Work ran late. Can I move the session to tomorrow evening?', 248, 118);
  actions(edit, 'Send corrected message', 'coach-speaking', 'Back to conversation', 'coach');
  chapterDefinitions.find(([name]) => name === 'Bumi and recovery')[1].splice(2, 0, 'transcript', 'transcript-correct', 'coach-speaking');

  for (const [key, tone] of [['voice', 'Warm'], ['voice-energetic', 'Energetic']]) {
    const p = screen(key, 'Voice preference · ' + tone, 'you');
    title(p, 'Bumi’s voice', 'One male Indian English voice, two deliveries.');
    cta(p, 'Warm', 22, 226, 167, tone === 'Warm' ? null : 'voice', tone === 'Warm' ? 'dark' : 'quiet');
    cta(p, 'Energetic', 199, 226, 169, tone === 'Energetic' ? null : 'voice-energetic', tone === 'Energetic' ? 'dark' : 'quiet');
    panel(p, tone + ' sample script', tone === 'Warm' ? '“No rush, Alex. How’s tomorrow looking?”' : '“You’re back, Alex. Ready for that run at half past five?”', 312, 107);
    panel(p, 'Rest and illness', 'Bumi speaks gently during recovery. Quiet hours and mute still apply.', 449, 107);
    actions(p, 'Use ' + tone.toLowerCase() + ' delivery', 'you', 'Review conversation', 'coach');
  }
  chapterDefinitions.find(([name]) => name === 'Settings and closure')[1].splice(2, 0, 'voice-energetic');
};
