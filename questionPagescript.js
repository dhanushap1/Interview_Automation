'use strict';

let mediaRecorder;
let recordedBlobs = [];
let videoBlobs = {};
let currentQuestion = 0;
let userStream;

const questions = [
  'Question 1: Tell something about yourself',
  'Question 2: Why should we hire you?',
  'Question 3: Where do you see yourself five years from now?'
];

// DOM references
const questionDiv = document.getElementById('question');
const recordBtn = document.getElementById('record');
const nextBtn = document.getElementById('next');
const submitBtn = document.getElementById('download');
const startBtn = document.getElementById('start');
const gumVideo = document.querySelector('video#gum');

// Initial UI setup
questionDiv.innerText = questions[currentQuestion];
recordBtn.disabled = true;
nextBtn.style.display = 'none';
submitBtn.disabled = true;

startBtn.addEventListener('click', async () => {
  const constraints = {
    audio: {
      echoCancellation: document.getElementById('echoCancellation').checked,
      autoGainControl: document.getElementById('autogaincontrol').checked,
      noiseSuppression: document.getElementById('noiseSuppression').checked
    },
    video: { width: 1280, height: 720 }
  };

  try {
    userStream = await navigator.mediaDevices.getUserMedia(constraints);
    gumVideo.srcObject = userStream;
    recordBtn.disabled = false;
    startBtn.style.display = 'none';
  } catch (e) {
    console.error('getUserMedia error:', e);
    alert('Could not access camera/microphone.');
  }
});

recordBtn.addEventListener('click', () => {
  if (recordBtn.textContent === 'Record') {
    recordedBlobs = [];
    startRecording();
    recordBtn.textContent = 'Stop Recording';
    nextBtn.style.display = 'none';
  } else {
    stopRecording();
    recordBtn.textContent = 'Record';
    recordBtn.disabled = true; // Disable until recording finishes
  }
});

nextBtn.addEventListener('click', () => {
  currentQuestion++;
  if (currentQuestion < questions.length) {
    questionDiv.innerText = questions[currentQuestion];
    nextBtn.style.display = 'none';
  }
});

submitBtn.addEventListener('click', () => {
  const formData = new FormData();
  for (let i = 1; i <= questions.length; i++) {
    if (videoBlobs[`question${i}`]) {
      formData.append(`question${i}`, videoBlobs[`question${i}`], `question${i}.webm`);
      alert("Upload successfull!!");
      window.location.href = "/recorded";

    }
  }

  fetch(`${window.origin}/analysis`, {
    method: 'POST',
    body: formData
  })
    .then(response => {
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      return response.text();
    })
    .then(data => {
      if (data.trim() === "success") {
        alert("Upload successfull!!");
        // Stop the video stream
       if (userStream) {
  userStream.getTracks().forEach(track => track.stop());
}

window.location.href = "/recorded";

      } else {
        alert("Upload failed: " + data);
      }
    })
    .catch(error => {
      console.error("Error during submission:", error);
      alert("An error occurred. Please try again.");
    });
});

function startRecording() {
  const options = { mimeType: 'video/webm;codecs=vp8,opus' }; // VP8 for OpenCV compatibility
  try {
    mediaRecorder = new MediaRecorder(userStream, options);
  } catch (e) {
    alert('MediaRecorder not supported.');
    console.error('MediaRecorder error:', e);
    return;
  }

  mediaRecorder.ondataavailable = (event) => {
    if (event.data && event.data.size > 0) {
      recordedBlobs.push(event.data);
    }
  };

  mediaRecorder.onstop = () => {
    const blob = new Blob(recordedBlobs, { type: 'video/webm' });
    videoBlobs[`question${currentQuestion + 1}`] = blob;
    console.log(`Saved recording for question ${currentQuestion + 1}`);

    // Enable buttons appropriately after recording
    if (currentQuestion === questions.length - 1) {
      submitBtn.disabled = false;
    } else {
      nextBtn.style.display = 'block';
    }

    recordBtn.disabled = false;
  };

  mediaRecorder.start();
}

function stopRecording() {
  mediaRecorder.stop();
}
