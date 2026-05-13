// Wait for DOM to be ready
document.addEventListener('DOMContentLoaded', () => {
    // Global variables
    let selectedMediaType = 'video';
    const API_BASE_URL = 'http://127.0.0.1:5000';
    
    // Get DOM elements
    const fileInput = document.getElementById('file-input');
    const fileDropZone = document.getElementById('file-drop-zone');
    const fileInfo = document.getElementById('file-info');
    const analyzeBtn = document.getElementById('analyze-btn');
    const mediaUrlInput = document.getElementById('media-url');
    
    // Media type selection
    document.querySelectorAll('.media-type-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            const type = btn.dataset.type;
            selectedMediaType = type;
            
            // Update active state
            document.querySelectorAll('.media-type-btn').forEach(b => {
                b.classList.remove('active');
            });
            btn.classList.add('active');
            
            // Update file input accept
            updateFileAccept(type);
        });
    });

    function updateFileAccept(type) {
        const acceptMap = {
            'video': 'video/*',
            'audio': 'audio/*',
            'image': 'image/*'
        };
        fileInput.accept = acceptMap[type] || 'video/*,audio/*,image/*';
    }

    // Show analyze button when URL is entered or file is selected
    function updateAnalyzeButton() {
        if (mediaUrlInput.value.trim() || fileInput.files[0]) {
            analyzeBtn.classList.add('show');
        } else {
            analyzeBtn.classList.remove('show');
        }
    }

    function showNotification(message, type = 'info') {
        // Keep UI simple in popup: use alert for now.
        alert(message);
    }

    function isValidHttpUrl(value) {
        try {
            const parsed = new URL(value);
            return parsed.protocol === 'http:' || parsed.protocol === 'https:';
        } catch (error) {
            return false;
        }
    }

    mediaUrlInput.addEventListener('input', updateAnalyzeButton);

// Drag and drop
['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
    fileDropZone.addEventListener(eventName, preventDefaults, false);
});

function preventDefaults(e) {
    e.preventDefault();
    e.stopPropagation();
}

['dragenter', 'dragover'].forEach(eventName => {
    fileDropZone.addEventListener(eventName, () => {
        fileDropZone.classList.add('dragover');
    });
});

['dragleave', 'drop'].forEach(eventName => {
    fileDropZone.addEventListener(eventName, () => {
        fileDropZone.classList.remove('dragover');
    });
});

fileDropZone.addEventListener('drop', (e) => {
    const files = e.dataTransfer.files;
    fileInput.files = files;
    handleFileSelect();
});

fileInput.addEventListener('change', handleFileSelect);

function handleFileSelect() {
    if (fileInput.files[0]) {
        const file = fileInput.files[0];
        const fileSizeMB = (file.size / (1024 * 1024)).toFixed(2);
        
        document.getElementById('file-name').textContent = file.name;
        document.getElementById('file-size').textContent = `${fileSizeMB} MB`;
        
        fileInfo.classList.add('show');
        updateAnalyzeButton();
    }
}

function clearFile() {
    fileInput.value = '';
    fileInfo.classList.remove('show');
    updateAnalyzeButton();
}

// Add event listener for clear button
document.getElementById('clear-file-btn').addEventListener('click', clearFile);

// Main Analyze Button
analyzeBtn.addEventListener('click', async () => {
    const url = mediaUrlInput.value.trim();
    const file = fileInput.files[0];
    
    if (!url && !file) {
        showNotification('Please enter a URL or select a file', 'error');
        return;
    }
    
    // URL takes precedence if both are provided
    if (url) {
        if (!isValidHttpUrl(url)) {
            showNotification('Please enter a valid URL starting with http:// or https://', 'error');
            return;
        }
        await analyzeMedia({ url, type: selectedMediaType });
    } else if (file) {
        await analyzeMedia({ file, type: selectedMediaType });
    }
});

// Main analysis function
async function analyzeMedia(data) {
    // Hide input section
    document.getElementById('input-section').style.display = 'none';
    
    // Show loading
    document.getElementById('loading').classList.add('show');
    
    try {
        const formData = new FormData();
        
        if (data.file) {
            console.log('Uploading file:', data.file.name);
            formData.append('file', data.file);
            formData.append('type', data.type);
        } else if (data.url) {
            console.log('Analyzing URL:', data.url);
            formData.append('url', data.url);
            formData.append('type', data.type);
        }
        
        console.log('Sending request to backend...');
        
        // Send to Flask backend
        const response = await fetch(`${API_BASE_URL}/api/analyze`, {
            method: 'POST',
            body: formData
        });
        
        if (!response.ok) {
            const errorData = await response.json();
            throw new Error(errorData.error || 'Analysis failed');
        }
        
        const result = await response.json();
        
        // Check for errors in result
        if (result.error) {
            throw new Error(result.error);
        }
        
        // Show results after delay for effect
        setTimeout(() => {
            displayResults(result);
        }, 1500);
        
    } catch (error) {
        console.error('Error:', error);
        document.getElementById('loading').classList.remove('show');
        
        const errorMsg = error instanceof Error
            ? error.message
            : (typeof error === 'string' ? error : 'Unknown analysis error');
        let helpText = '';
        
        // Provide specific help for common errors
        if (errorMsg.includes('download') || errorMsg.includes('URL')) {
            helpText = '\n\nTips for URL analysis:\n• Try downloading the file and using File Upload instead\n• Make sure the URL is direct (not a webpage)\n• Check if the URL requires authentication\n• Some URLs may block automated downloads';
        } else if (errorMsg.includes('Connection')) {
            helpText = '\n\nMake sure Flask server is running:\n  python app.py';
        }
        
        alert(`⚠️ Analysis Error!\n\n${errorMsg}${helpText}`);
        document.getElementById('input-section').style.display = 'block';
    }
}

// Display results
function displayResults(data) {
    document.getElementById('loading').classList.remove('show');
    document.getElementById('results').classList.add('show');
    
    // Handle error status
    if (data.status === 'ERROR' || data.error) {
        alert(`Analysis Error: ${data.error || 'Unknown error occurred'}`);
        resetExtension();
        return;
    }
    
    const isGenerated = data.status === 'GENERATED';
    const resultCard = document.getElementById('result-card');
    const resultIcon = document.getElementById('result-icon');
    const resultStatus = document.getElementById('result-status');
    const resultConfidence = document.getElementById('result-confidence');
    const progressFill = document.getElementById('progress-fill');
    const mediaLabelMap = {
        video: 'VIDEO',
        audio: 'AUDIO',
        image: 'IMAGE'
    };
    const resolvedMediaType = data.media_type || selectedMediaType;
    const mediaLabel = mediaLabelMap[resolvedMediaType] || 'MEDIA';
    
    // Set icon and status
    if (isGenerated) {
        resultIcon.textContent = '⚠️';
        resultStatus.textContent = `AI GENERATED ${mediaLabel}`;
        resultStatus.style.color = '#ef4444';
        resultCard.style.borderColor = '#ef4444';
        resultConfidence.textContent = '';
        resultConfidence.className = 'result-confidence';
        resultConfidence.style.background = 'rgba(239, 68, 68, 0.2)';
        resultConfidence.style.color = '#ef4444';
        resultConfidence.style.border = '1px solid rgba(239, 68, 68, 0.3)';
        progressFill.style.background = 'linear-gradient(90deg, #ef4444, #dc2626)';
    } else {
        resultIcon.textContent = '✓';
        resultStatus.textContent = `REAL ${mediaLabel}`;
        resultStatus.style.color = '#10b981';
        resultCard.style.borderColor = '#10b981';
        resultConfidence.textContent = '';
        resultConfidence.className = 'result-confidence';
        resultConfidence.style.background = 'rgba(16, 185, 129, 0.2)';
        resultConfidence.style.color = '#10b981';
        resultConfidence.style.border = '1px solid rgba(16, 185, 129, 0.3)';
        progressFill.style.background = 'linear-gradient(90deg, #10b981, #059669)';
    }
    
    progressFill.style.width = '100%';
    
    // Set reports - handle all media types
    const audioReport = data.audio_report || 'No audio analysis available';
    const visualReport = data.video_report || data.image_report || 'No visual analysis available';
    
    document.getElementById('audio-report').textContent = audioReport;
    document.getElementById('visual-report').textContent = visualReport;
    
    // Store result for report download
    window.lastResult = data;
}

// Reset extension
function resetExtension() {
    // Clear inputs
    mediaUrlInput.value = '';
    clearFile();
    
    // Hide results
    document.getElementById('results').classList.remove('show');
    document.getElementById('loading').classList.remove('show');
    
    // Show input section
    document.getElementById('input-section').style.display = 'block';
    
    // Hide analyze button
    analyzeBtn.classList.remove('show');
}

// Download report
function downloadReport() {
    if (!window.lastResult) return;
    
    const report = {
        timestamp: new Date().toISOString(),
        status: window.lastResult.status,
        confidence: window.lastResult.confidence,
        mediaType: window.lastResult.media_type || selectedMediaType,
        audioAnalysis: window.lastResult.audio_report,
        visualAnalysis: window.lastResult.video_report || window.lastResult.image_report,
        verdict: window.lastResult.status === 'GENERATED' ? 'AI-Generated/Deepfake Detected' : 'Authentic Media Verified'
    };
    
    const blob = new Blob([JSON.stringify(report, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `ai-media-guard-report-${Date.now()}.json`;
    a.click();
    URL.revokeObjectURL(url);
}

    // Add event listeners for action buttons
    document.getElementById('reset-btn').addEventListener('click', resetExtension);
    document.getElementById('download-btn').addEventListener('click', downloadReport);

    // Check if Flask server is running
    checkServerStatus();
    
    // Helper functions
    async function checkServerStatus() {
        try {
            const response = await fetch(`${API_BASE_URL}/api/status`, {
                method: 'GET',
            });
            if (!response.ok) {
                console.warn('Flask server may not be running');
            }
        } catch (error) {
            console.warn('Flask server is not accessible. Please start it with: python app.py');
        }
    }
});
