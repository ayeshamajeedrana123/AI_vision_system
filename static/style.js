/* =========================================================
   AI VISION DETECTION SYSTEM
   Frontend JavaScript
   ========================================================= */

// ===============================
// Elements
// ===============================

const camera = document.getElementById("camera");
const cameraPlaceholder = document.getElementById("cameraPlaceholder");
const cameraContainer = document.querySelector(".camera-container");
const cameraStatus = document.getElementById("cameraStatus");
const resolutionReadout = document.getElementById("resolutionReadout");
const statusText = document.getElementById("statusText");

const startCameraButton = document.getElementById("startCamera");
const stopCameraButton = document.getElementById("stopCamera");
const detectButton = document.getElementById("detectButton");

// Result elements
const peopleCount = document.getElementById("peopleCount");
const faceCount = document.getElementById("faceCount");
const handCount = document.getElementById("handCount");
const fingerCount = document.getElementById("fingerCount");

// Meter elements
const peopleMeter = document.getElementById("peopleMeter");
const faceMeter = document.getElementById("faceMeter");
const handMeter = document.getElementById("handMeter");
const fingerMeter = document.getElementById("fingerMeter");

// Status elements
const analysisStatus = document.getElementById("analysisStatus");
const peopleStatus = document.getElementById("peopleStatus");
const faceStatus = document.getElementById("faceStatus");
const handStatus = document.getElementById("handStatus");
const fingerStatus = document.getElementById("fingerStatus");

// ===============================
// Camera state
// ===============================

let cameraStream = null;

// A rough scale used only to size the meter bars (not a hard cap on values).
const METER_SCALE = 10;

// ===============================
// Start Camera
// ===============================

async function startCamera() {
  try {
    cameraStream = await navigator.mediaDevices.getUserMedia({
      video: {
        width: { ideal: 1280 },
        height: { ideal: 720 }
      },
      audio: false
    });

    camera.srcObject = cameraStream;
    camera.style.display = "block";
    cameraPlaceholder.style.display = "none";
    cameraContainer.classList.add("camera-active");

    cameraStatus.textContent = "Camera connected";
    statusText.textContent = "SYS.ACTIVE";
    analysisStatus.textContent = "Monitoring";

    startCameraButton.disabled = true;
    stopCameraButton.disabled = false;

    camera.addEventListener("loadedmetadata", updateResolutionReadout, { once: true });
  } catch (error) {
    console.error("Camera error:", error);

    cameraStatus.textContent = "Camera access denied";
    statusText.textContent = "SYS.ERROR";

    alert("Unable to access your camera. Please allow camera permission in your browser.");
  }
}

// ===============================
// Stop Camera
// ===============================

function stopCamera() {
  if (cameraStream) {
    const tracks = cameraStream.getTracks();
    tracks.forEach(track => track.stop());
    cameraStream = null;
  }

  camera.srcObject = null;
  camera.style.display = "none";
  cameraPlaceholder.style.display = "flex";
  cameraContainer.classList.remove("camera-active");

  cameraStatus.textContent = "Camera not started";
  resolutionReadout.textContent = "—×—";
  statusText.textContent = "SYS.READY";
  analysisStatus.textContent = "Standby";

  startCameraButton.disabled = false;
  stopCameraButton.disabled = true;
}

// ===============================
// Resolution readout
// ===============================

function updateResolutionReadout() {
  if (camera.videoWidth && camera.videoHeight) {
    resolutionReadout.textContent = `${camera.videoWidth}×${camera.videoHeight}`;
  }
}

// ===============================
// Update Number + Meter
// ===============================

function updateNumber(element, value) {
  element.textContent = value ?? 0;
}

function updateMeter(element, value) {
  const percent = Math.max(0, Math.min(100, ((value ?? 0) / METER_SCALE) * 100));
  element.style.width = `${percent}%`;
}

// ===============================
// Update Detection Results
// ===============================

function updateResults(data) {
  /*
    Current FastAPI response may look like:

    {
      "people": [1, [...]],
      "faces": 1,
      "hands": 2,
      "fingers": 10
    }

    So we support that structure here.
  */

  let people = 0;

  if (Array.isArray(data.people)) {
    people = data.people[0] ?? 0;
  } else {
    people = data.people ?? 0;
  }

  updateNumber(peopleCount, people);
  updateNumber(faceCount, data.faces);
  updateNumber(handCount, data.hands);
  updateNumber(fingerCount, data.fingers);

  updateMeter(peopleMeter, people);
  updateMeter(faceMeter, data.faces);
  updateMeter(handMeter, data.hands);
  updateMeter(fingerMeter, data.fingers);

  // Update status rows
  peopleStatus.textContent = `${people} detected`;
  faceStatus.textContent = `${data.faces ?? 0} detected`;
  handStatus.textContent = `${data.hands ?? 0} detected`;
  fingerStatus.textContent = `${data.fingers ?? 0} detected`;

  analysisStatus.textContent = "Detection Complete";
  statusText.textContent = "SYS.ACTIVE";
}

// ===============================
// Call FastAPI
// ===============================

async function detectObjects() {
  try {
    analysisStatus.textContent = "Analyzing...";
    detectButton.disabled = true;

    // Take a snapshot of the current video frame
    const canvas = document.createElement("canvas");
    canvas.width = camera.videoWidth;
    canvas.height = camera.videoHeight;
    canvas.getContext("2d").drawImage(camera, 0, 0);

    // Convert the snapshot into an image file to send
    const blob = await new Promise(resolve => canvas.toBlob(resolve, "image/jpeg"));
    const formData = new FormData();
    formData.append("file", blob, "frame.jpg");

    // Send it to the backend
    const response = await fetch("/detect", {
      method: "POST",
      body: formData
    });

    if (!response.ok) {
      throw new Error(`HTTP Error: ${response.status}`);
    }

    const data = await response.json();
    updateResults(data);
  } catch (error) {
    console.error("Detection error:", error);
    analysisStatus.textContent = "Detection Error";
    statusText.textContent = "SYS.ERROR";
  } finally {
    detectButton.disabled = false;
  }
}

// ===============================
// Button events
// ===============================

startCameraButton.addEventListener("click", startCamera);
stopCameraButton.addEventListener("click", stopCamera);
detectButton.addEventListener("click", detectObjects);

// ===============================
// Initial state
// ===============================

analysisStatus.textContent = "Standby";
console.log("AI Vision Detection System frontend loaded.");