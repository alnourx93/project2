// Global variables
let songFile = null;
let referenceFile = null;
let currentJobId = null;

// Initialize the app
document.addEventListener('DOMContentLoaded', function() {
    initializeUploads();
    initializeSettings();
});

// Initialize file uploads
function initializeUploads() {
    const songInput = document.getElementById('songInput');
    const referenceInput = document.getElementById('referenceInput');
    const songUploadArea = document.getElementById('songUploadArea');
    const referenceUploadArea = document.getElementById('referenceUploadArea');

    // Song upload
    songInput.addEventListener('change', (e) => handleSongUpload(e.target.files[0]));

    // Reference upload
    referenceInput.addEventListener('change', (e) => handleReferenceUpload(e.target.files[0]));

    // Drag and drop for song
    setupDragAndDrop(songUploadArea, handleSongUpload);

    // Drag and drop for reference
    setupDragAndDrop(referenceUploadArea, handleReferenceUpload);
}

// Setup drag and drop
function setupDragAndDrop(element, handler) {
    element.addEventListener('dragover', (e) => {
        e.preventDefault();
        element.classList.add('drag-over');
    });

    element.addEventListener('dragleave', () => {
        element.classList.remove('drag-over');
    });

    element.addEventListener('drop', (e) => {
        e.preventDefault();
        element.classList.remove('drag-over');
        const file = e.dataTransfer.files[0];
        if (file) {
            handler(file);
        }
    });
}

// Handle song upload
async function handleSongUpload(file) {
    if (!file) return;

    // Validate file type
    const validTypes = ['.mp3', '.wav', '.flac', '.ogg', '.m4a'];
    const fileExt = '.' + file.name.split('.').pop().toLowerCase();

    if (!validTypes.includes(fileExt)) {
        alert('Invalid file type. Please upload MP3, WAV, FLAC, OGG, or M4A');
        return;
    }

    // Show loading
    showLoading('Uploading song...');

    try {
        const formData = new FormData();
        formData.append('file', file);

        const response = await fetch('/api/upload-song', {
            method: 'POST',
            body: formData
        });

        if (!response.ok) {
            throw new Error('Upload failed');
        }

        const data = await response.json();
        songFile = data;

        // Update UI
        document.getElementById('songFileName').textContent = file.name;
        document.getElementById('songFileSize').textContent = formatFileSize(data.size);
        document.getElementById('songFileDuration').textContent = formatDuration(data.duration);
        document.getElementById('songInfo').style.display = 'flex';
        document.getElementById('songUploadArea').style.display = 'none';

        checkReadyToProcess();
        hideLoading();
    } catch (error) {
        console.error('Error uploading song:', error);
        alert('Error uploading song. Please try again.');
        hideLoading();
    }
}

// Handle reference upload
async function handleReferenceUpload(file) {
    if (!file) return;

    // Validate file type
    const validTypes = ['.mp3', '.wav', '.flac', '.ogg', '.m4a'];
    const fileExt = '.' + file.name.split('.').pop().toLowerCase();

    if (!validTypes.includes(fileExt)) {
        alert('Invalid file type. Please upload MP3, WAV, FLAC, OGG, or M4A');
        return;
    }

    // Check if vocal separation is requested
    const separateVocals = document.getElementById('separateVocalsCheck').checked;

    // Show loading
    const loadingMsg = separateVocals ? 'Uploading and separating vocals...' : 'Uploading reference voice...';
    showLoading(loadingMsg);

    try {
        const formData = new FormData();
        formData.append('file', file);
        formData.append('separate_vocals', separateVocals);

        const response = await fetch('/api/upload-reference', {
            method: 'POST',
            body: formData
        });

        if (!response.ok) {
            throw new Error('Upload failed');
        }

        const data = await response.json();
        referenceFile = data;

        // Update UI
        let fileName = file.name;
        if (data.vocals_separated) {
            fileName += ' (vocals extracted)';
        }
        document.getElementById('referenceFileName').textContent = fileName;
        document.getElementById('referenceFileSize').textContent = formatFileSize(data.size);
        document.getElementById('referenceFileDuration').textContent = formatDuration(data.duration);
        document.getElementById('referenceInfo').style.display = 'flex';
        document.getElementById('referenceUploadArea').style.display = 'none';

        checkReadyToProcess();
        hideLoading();
    } catch (error) {
        console.error('Error uploading reference:', error);
        alert('Error uploading reference voice. Please try again.');
        hideLoading();
    }
}

// Remove song
function removeSong() {
    songFile = null;
    document.getElementById('songInfo').style.display = 'none';
    document.getElementById('songUploadArea').style.display = 'block';
    document.getElementById('songInput').value = '';
    checkReadyToProcess();
}

// Remove reference
function removeReference() {
    referenceFile = null;
    document.getElementById('referenceInfo').style.display = 'none';
    document.getElementById('referenceUploadArea').style.display = 'block';
    document.getElementById('referenceInput').value = '';
    checkReadyToProcess();
}

// Initialize settings
function initializeSettings() {
    const pitchShift = document.getElementById('pitchShift');
    const vocalGain = document.getElementById('vocalGain');
    const instrumentalGain = document.getElementById('instrumentalGain');

    pitchShift.addEventListener('input', (e) => {
        document.getElementById('pitchShiftValue').textContent = e.target.value;
    });

    vocalGain.addEventListener('input', (e) => {
        document.getElementById('vocalGainValue').textContent = e.target.value + '%';
    });

    instrumentalGain.addEventListener('input', (e) => {
        document.getElementById('instrumentalGainValue').textContent = e.target.value + '%';
    });
}

// Check if ready to process
function checkReadyToProcess() {
    const processBtn = document.getElementById('processBtn');
    if (songFile && referenceFile) {
        processBtn.disabled = false;
    } else {
        processBtn.disabled = true;
    }
}

// Process audio
async function processAudio() {
    if (!songFile || !referenceFile) {
        alert('Please upload both song and reference voice');
        return;
    }

    // Get settings
    const pitchShift = parseInt(document.getElementById('pitchShift').value);
    const vocalGain = parseFloat(document.getElementById('vocalGain').value) / 100;
    const instrumentalGain = parseFloat(document.getElementById('instrumentalGain').value) / 100;

    // Hide other sections
    document.getElementById('errorSection').style.display = 'none';
    document.getElementById('resultSection').style.display = 'none';

    // Show progress
    document.getElementById('progressSection').style.display = 'block';
    updateProgress(0, 'Starting processing...');

    try {
        // Start processing
        const formData = new FormData();
        formData.append('song_path', songFile.path);
        formData.append('reference_path', referenceFile.path);
        formData.append('pitch_shift', pitchShift);
        formData.append('vocal_gain', vocalGain);
        formData.append('instrumental_gain', instrumentalGain);

        const response = await fetch('/api/process', {
            method: 'POST',
            body: formData
        });

        if (!response.ok) {
            throw new Error('Processing failed to start');
        }

        const data = await response.json();
        currentJobId = data.job_id;

        // Poll for status
        pollStatus();
    } catch (error) {
        console.error('Error starting processing:', error);
        showError('Failed to start processing. Please try again.');
    }
}

// Poll status
async function pollStatus() {
    if (!currentJobId) return;

    try {
        const response = await fetch(`/api/status/${currentJobId}`);

        if (!response.ok) {
            throw new Error('Failed to get status');
        }

        const data = await response.json();

        // Update progress
        updateProgress(data.progress, data.message);

        // Update steps
        if (data.progress >= 10 && data.progress < 40) {
            setStepActive(1);
        } else if (data.progress >= 40 && data.progress < 70) {
            setStepActive(2);
        } else if (data.progress >= 70) {
            setStepActive(3);
        }

        // Check status
        if (data.status === 'completed') {
            showResult();
        } else if (data.status === 'failed') {
            showError(data.error || 'Processing failed');
        } else {
            // Continue polling
            setTimeout(pollStatus, 1000);
        }
    } catch (error) {
        console.error('Error polling status:', error);
        showError('Lost connection to server. Please try again.');
    }
}

// Update progress
function updateProgress(percent, message) {
    document.getElementById('progressBar').style.width = percent + '%';
    document.getElementById('progressPercent').textContent = Math.round(percent) + '%';
    document.getElementById('progressMessage').textContent = message;
}

// Set step active
function setStepActive(stepNumber) {
    document.querySelectorAll('.step').forEach((step, index) => {
        if (index < stepNumber) {
            step.classList.add('active');
        } else {
            step.classList.remove('active');
        }
    });
}

// Show result
function showResult() {
    document.getElementById('progressSection').style.display = 'none';
    document.getElementById('resultSection').style.display = 'block';

    // Set audio source
    const audio = document.getElementById('resultAudio');
    audio.src = `/api/download/${currentJobId}`;
}

// Download result
function downloadResult() {
    if (currentJobId) {
        window.location.href = `/api/download/${currentJobId}`;
    }
}

// Show error
function showError(message) {
    document.getElementById('progressSection').style.display = 'none';
    document.getElementById('errorSection').style.display = 'block';
    document.getElementById('errorMessage').textContent = message;
}

// Reset app
function resetApp() {
    // Clear files
    removeSong();
    removeReference();

    // Hide sections
    document.getElementById('progressSection').style.display = 'none';
    document.getElementById('resultSection').style.display = 'none';
    document.getElementById('errorSection').style.display = 'none';

    // Reset progress
    updateProgress(0, 'Ready to process');
    document.querySelectorAll('.step').forEach(step => step.classList.remove('active'));

    // Clear job ID
    currentJobId = null;

    // Reset settings
    document.getElementById('pitchShift').value = 0;
    document.getElementById('vocalGain').value = 100;
    document.getElementById('instrumentalGain').value = 100;
    document.getElementById('pitchShiftValue').textContent = '0';
    document.getElementById('vocalGainValue').textContent = '100%';
    document.getElementById('instrumentalGainValue').textContent = '100%';
}

// Utility functions
function formatFileSize(bytes) {
    if (bytes < 1024) return bytes + ' B';
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(2) + ' KB';
    return (bytes / (1024 * 1024)).toFixed(2) + ' MB';
}

function formatDuration(seconds) {
    const mins = Math.floor(seconds / 60);
    const secs = Math.floor(seconds % 60);
    return `${mins}:${secs.toString().padStart(2, '0')}`;
}

function showLoading(message) {
    // You can implement a loading overlay here
    console.log('Loading:', message);
}

function hideLoading() {
    // Hide loading overlay
    console.log('Loading complete');
}
