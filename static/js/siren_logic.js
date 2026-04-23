// static/js/siren_logic.js

let audioCtx = null;
let alarmInterval = null;
let isMuted = false;
let previousLevel = 'grønn'; // 🌟 ذاكرة النظام لمعرفة هل الخطر زاد أم لا

function startSiren(level) {
    if (isMuted) return;

    if (!audioCtx) {
        audioCtx = new (window.AudioContext || window.webkitAudioContext)();
    }
    if (audioCtx.state === 'suspended') {
        audioCtx.resume();
    }

    if (alarmInterval) return;

    let muteBtn = document.getElementById('mute-alarm-btn');
    if (muteBtn) muteBtn.classList.remove('hidden');

    let highTone = true;
    
    // 🌟 تحديد سرعة وحدة الصوت بناءً على مستوى الخطر
    let intervalSpeed = (level === 'rød') ? 300 : 500; // الأحمر أسرع بكثير!
    let toneHigh = (level === 'rød') ? 900 : 700;
    let toneLow = (level === 'rød') ? 700 : 500;

    alarmInterval = setInterval(() => {
        if (!audioCtx) return;
        const osc = audioCtx.createOscillator();
        const gain = audioCtx.createGain();
        
        osc.type = 'square'; 
        osc.frequency.value = highTone ? toneHigh : toneLow; 
        
        // الصوت الأحمر أعلى قليلاً من البرتقالي
        gain.gain.setValueAtTime((level === 'rød' ? 0.15 : 0.1), audioCtx.currentTime); 
        
        osc.connect(gain);
        gain.connect(audioCtx.destination);
        
        osc.start();
        osc.stop(audioCtx.currentTime + (intervalSpeed / 1000) - 0.1);
        highTone = !highTone;
    }, intervalSpeed);
}

function stopSiren() {
    if (alarmInterval) {
        clearInterval(alarmInterval);
        alarmInterval = null;
    }
}

window.muteSiren = function() {
    stopSiren();
    isMuted = true;
    let muteBtn = document.getElementById('mute-alarm-btn');
    if (muteBtn) muteBtn.classList.add('hidden');
};

window.checkSiren = function(level) {
    // 🧠 منطق التصعيد (Kriseeskalering):
    // إذا تغير مستوى الخطر (مثلاً من برتقالي إلى أحمر)، يجب كسر الإسكات فوراً!
    if (level !== previousLevel) {
        if (level === 'rød' || level === 'oransje') {
            isMuted = false; // نلغي الإسكات القديم
            stopSiren();     // نوقف الصافرة القديمة لتبدأ الجديدة بإيقاع مختلف
        }
    }
    previousLevel = level; // تحديث الذاكرة

    if (level === 'oransje' || level === 'rød') {
        startSiren(level); // نمرر مستوى الخطر للصافرة
    } else {
        isMuted = false; 
        stopSiren();
        let muteBtn = document.getElementById('mute-alarm-btn');
        if(muteBtn) muteBtn.classList.add('hidden');
    }
};

// تفعيل الصوت عند أول نقرة
document.body.addEventListener('click', function() {
    if (!audioCtx) audioCtx = new (window.AudioContext || window.webkitAudioContext)();
    if (audioCtx.state === 'suspended') audioCtx.resume();
}, { once: true });