// Background service worker for Chrome extension
console.log('AI Media Guard background service worker loaded');

// Listen for extension installation
chrome.runtime.onInstalled.addListener(() => {
    console.log('AI Media Guard extension installed');
});

// Listen for messages from popup or content scripts
chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
    if (request.action === 'analyzeMedia') {
        // Handle media analysis requests
        handleMediaAnalysis(request.data)
            .then(result => sendResponse({ success: true, data: result }))
            .catch(error => sendResponse({ success: false, error: error.message }));
        return true; // Keep the message channel open for async response
    }
});

async function handleMediaAnalysis(data) {
    // This can be extended for additional background processing
    // For now, the main logic is in popup.js
    return { status: 'processing' };
}
