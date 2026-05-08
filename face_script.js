const video = document.getElementById('video');
const noteId = document.getElementById('note_id').value;
const emotionStatus = document.getElementById('emotion-status');

// 1. EMOJI MAPPING (Naya Add Kiya Hai)
const emotionEmojiMap = {
    'happy': { emoji: '😊', description: 'User is Happy.!' },
    'sad': { emoji: '😥', description: 'User is Sad. !' },
    'angry': { emoji: '😠', description: 'User is Angry. !' }, 
    'fearful': { emoji: '😨', description: 'User is faerful. !' },
    'disgusted': { emoji: '🤢', description: 'User is Disgusted. !' },
    'surprised': { emoji: '😯', description: 'User is Surprised. !' },
    'neutral': { emoji: '😐', description: 'User is Neutral. !' }
};

// 2. Load AI Models
Promise.all([
  faceapi.nets.tinyFaceDetector.loadFromUri('/static/models'),
  faceapi.nets.faceExpressionNet.loadFromUri('/static/models')
]).then(startVideo);

// 3. Start Webcam
function startVideo() {
    emotionStatus.innerHTML = "Starting Camera...";
    navigator.mediaDevices.getUserMedia({ video: true })
        .then(stream => {
            video.srcObject = stream;
        })
        .catch(err => {
            console.error(err);
            emotionStatus.innerHTML = "Camera access denied!";
        });
}

// 4. Analyze Expressions when Video Plays
video.addEventListener('play', () => {
    emotionStatus.innerHTML = "Analyzing Face...";
    
    // Har 4 second mein chehra check karega
    setInterval(async () => {
        const detections = await faceapi.detectAllFaces(video, new faceapi.TinyFaceDetectorOptions()).withFaceExpressions();
        
        if (detections.length > 0) {
            const expressions = detections[0].expressions;
            
            // Sabse zyada probability wala emotion nikalo
            let highestEmotion = "";
            let maxProbability = 0;
            
            for (const [emotion, probability] of Object.entries(expressions)) {
                if (probability > maxProbability) {
                    maxProbability = probability;
                    highestEmotion = emotion;
                }
            }
            
            // --- EMOJI UI UPDATE LOGIC ---
            // Mapping se data nikal kar screen par dikhao
            const emotionData = emotionEmojiMap[highestEmotion] || emotionEmojiMap['neutral'];
            
            emotionStatus.innerHTML = `
                <span style="font-size: 50px;">${emotionData.emoji}</span> <br>
                <strong style="color: #0275d8;">${highestEmotion.toUpperCase()}</strong> <br>
                <small style="color: #555; font-size: 14px;">${emotionData.description}</small>
            `;
            // -----------------------------

            // Send this emotion to Flask Backend
            fetch('/api/feedback', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ note_id: noteId, emotion: highestEmotion })
            });
            
        } else {
            emotionStatus.innerHTML = "No face detected";
        }
    }, 4000); 
});