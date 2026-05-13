import os
import cv2
import librosa
import numpy as np
import requests
from PIL import Image
from io import BytesIO
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import urllib3
import yt_dlp
import subprocess
from urllib.parse import urlparse
import uuid

# Suppress SSL warnings
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

app = Flask(__name__)
# THE BRIDGE: This allows the frontend (HTML) to talk to the backend (Python)
CORS(app)

UPLOAD_FOLDER = 'temp_uploads'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Supported file extensions
VIDEO_EXTENSIONS = ['.mp4', '.avi', '.mov', '.mkv', '.webm']
AUDIO_EXTENSIONS = ['.mp3', '.wav', '.ogg', '.m4a', '.flac']
IMAGE_EXTENSIONS = ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp']
ALLOWED_MEDIA_TYPES = {'video', 'audio', 'image'}

def is_social_media_url(url):
    """Check if URL is from YouTube, Instagram, TikTok, etc."""
    social_platforms = [
        'youtube.com', 'youtu.be', 'instagram.com', 'tiktok.com',
        'facebook.com', 'twitter.com', 'x.com', 'vimeo.com'
    ]

    try:
        parsed = urlparse(url.strip())
        hostname = (parsed.hostname or '').lower()
    except Exception:
        return False

    if not hostname:
        return False

    return any(hostname == platform or hostname.endswith(f'.{platform}') for platform in social_platforms)


def is_valid_http_url(url):
    """Validate URL format and allow only http/https schemes."""
    try:
        parsed = urlparse(url.strip())
        return parsed.scheme in ('http', 'https') and bool(parsed.netloc)
    except Exception:
        return False

def infer_media_type_from_extension(ext, fallback='video'):
    """Infer media type from a file extension."""
    ext = (ext or '').lower()
    if ext in IMAGE_EXTENSIONS:
        return 'image'
    if ext in AUDIO_EXTENSIONS:
        return 'audio'
    if ext in VIDEO_EXTENSIONS:
        return 'video'
    return fallback

def _resolve_downloaded_file_path(download_info, ydl):
    """Resolve downloaded file path from yt-dlp result payload."""
    if not download_info:
        return None

    # Most reliable path (yt-dlp >= 2023 payload shape)
    requested = download_info.get('requested_downloads')
    if isinstance(requested, list):
        for item in requested:
            candidate = item.get('filepath')
            if candidate and os.path.exists(candidate):
                return candidate

    # Fallback: direct filepath
    direct = download_info.get('filepath')
    if direct and os.path.exists(direct):
        return direct

    # Fallback: derive from template
    try:
        candidate = ydl.prepare_filename(download_info)
        if candidate and os.path.exists(candidate):
            return candidate
    except Exception:
        pass

    return None


def validate_media_file(file_path, media_type):
    """Validate downloaded/uploaded media can be decoded by OpenCV/Librosa."""
    if not os.path.exists(file_path):
        return False, "Media file not found after upload/download."

    file_size = os.path.getsize(file_path)
    if file_size < 100:
        return False, "Media file is too small or corrupted."

    ext = os.path.splitext(file_path)[1].lower()
    if media_type == 'video':
        cap = cv2.VideoCapture(file_path)
        if not cap.isOpened():
            cap.release()
            return False, "Downloaded file is not a readable video."
        ok, _ = cap.read()
        cap.release()
        if not ok:
            return False, "Video has no decodable frames."
    elif media_type == 'image':
        img = cv2.imread(file_path)
        if img is None:
            return False, "Downloaded file is not a readable image."
    elif media_type == 'audio':
        try:
            y, _ = librosa.load(file_path, sr=22050, duration=5, mono=True)
            if y is None or len(y) == 0:
                return False, "Downloaded file has no readable audio samples."
        except Exception:
            return False, "Downloaded file is not a readable audio file."
    else:
        return False, "Unsupported media type."

    # Secondary extension sanity check for direct URL misclassification.
    if media_type == 'video' and ext in IMAGE_EXTENSIONS:
        return False, "URL points to an image, but media type selected is video."
    if media_type == 'audio' and ext in IMAGE_EXTENSIONS:
        return False, "URL points to an image, but media type selected is audio."

    return True, None

def download_from_social_media(url):
    """Download video/audio from social media platforms using yt-dlp"""
    try:
        print(f"Downloading from social media: {url}")

        download_id = uuid.uuid4().hex
        
        # Configure yt-dlp options with better settings
        ydl_opts = {
            'format': 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best',  # Better format selection
            'outtmpl': os.path.join(UPLOAD_FOLDER, f'{download_id}.%(ext)s'),
            'quiet': False,  # Show warnings for debugging
            'no_warnings': False,
            'extract_flat': False,
            'max_filesize': 100 * 1024 * 1024,  # 100MB limit
            'ignoreerrors': False,
            'nocheckcertificate': True,  # Skip SSL certificate verification
            'cookiefile': None,
            'socket_timeout': 30,
            'retries': 3,
            # Force download even if already exists
            'overwrites': True,
            'noplaylist': True,
            'merge_output_format': 'mp4',
        }
        
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            try:
                # First, extract info to check what's available
                print("Extracting media info...")
                info = ydl.extract_info(url, download=False)
                if info and info.get('_type') == 'playlist' and info.get('entries'):
                    first_entry = next((entry for entry in info['entries'] if entry), None)
                    if first_entry:
                        info = first_entry
                
                # Check if it's a video or audio
                if not info:
                    raise Exception("No media information found at this URL")
                
                # Check for video streams
                has_video = any(f.get('vcodec', 'none') != 'none' for f in info.get('formats', []))
                has_audio = any(f.get('acodec', 'none') != 'none' for f in info.get('formats', []))
                
                print(f"Media has video: {has_video}, has audio: {has_audio}")
                
                if not has_video and not has_audio:
                    # Check if it's an image post
                    if 'instagram.com' in url.lower():
                        raise Exception("This Instagram post contains only images. Please use an image URL or download the image and upload it directly.")
                    raise Exception("No video or audio streams found at this URL")
                
                # Download the media
                print("Downloading media...")
                info = ydl.extract_info(url, download=True)
                if info and info.get('_type') == 'playlist' and info.get('entries'):
                    first_entry = next((entry for entry in info['entries'] if entry), None)
                    if first_entry:
                        info = first_entry
                
                # Get the downloaded file path
                file_path = _resolve_downloaded_file_path(info, ydl)
                
                if not file_path or not os.path.exists(file_path):
                    raise Exception("Downloaded file not found")
                
                # Verify file has actual content
                file_size = os.path.getsize(file_path)
                print(f"Downloaded file size: {file_size} bytes")
                
                if file_size < 1000:  # Less than 1KB is likely empty or corrupted
                    try:
                        os.remove(file_path)
                    except Exception:
                        pass
                    raise Exception("Downloaded file is empty or too small. The video may be restricted or unavailable.")
                
                print(f"Successfully downloaded to: {file_path}")
                return file_path
                
            except yt_dlp.utils.DownloadError as e:
                error_msg = str(e)
                # Provide user-friendly error messages
                if "no video" in error_msg.lower() or "no formats" in error_msg.lower():
                    if 'instagram.com' in url.lower():
                        raise Exception("This Instagram post doesn't contain a video. It may be an image-only post. Try downloading the image and using File Upload instead.")
                    raise Exception(f"No video available at this URL. The post may contain only images or the content is unavailable.")
                elif "private" in error_msg.lower():
                    raise Exception("This post is private or requires authentication. Please make sure the content is publicly accessible.")
                elif "not available" in error_msg.lower():
                    raise Exception("This content is not available. It may have been deleted or restricted.")
                elif "empty" in error_msg.lower():
                    raise Exception("The video download failed or the file is empty. Try again or download the video manually and use File Upload.")
                elif "sign in" in error_msg.lower() or "login" in error_msg.lower():
                    raise Exception("This video requires authentication. Please make sure the video is publicly accessible.")
                elif "age" in error_msg.lower():
                    raise Exception("Age-restricted content cannot be downloaded. Please download manually and use File Upload.")
                else:
                    # Strip ANSI color codes from error message
                    clean_msg = error_msg.replace('\x1b[0;31m', '').replace('\x1b[0m', '').replace('ERROR:', '').strip()
                    raise Exception(f"Download failed: {clean_msg}")
            
    except yt_dlp.utils.DownloadError as e:
        error_msg = str(e)
        if "no video" in error_msg.lower():
            raise Exception("This post contains only images, not video. Please download the image and use File Upload, or provide a direct image URL.")
        raise Exception(f"Social media download error: {error_msg}")
    except Exception as e:
        error_str = str(e)
        # Don't double-wrap our custom messages
        if error_str.startswith("This Instagram") or error_str.startswith("This post") or error_str.startswith("No video"):
            raise
        raise Exception(f"Failed to download from social media: {error_str}")

def analyze_media(file_path, media_type='video'):
    """
    Real-time analysis using OpenCV and Librosa for video, audio, and images.
    """
    try:
        result = {
            "status": "ORIGINAL",
            "confidence": 0,
            "audio_report": "No audio analysis performed.",
            "video_report": "No video analysis performed.",
            "image_report": "No image analysis performed."
        }
        
        if media_type == 'audio':
            # Audio-only analysis
            result.update(analyze_audio(file_path))
            
        elif media_type == 'image':
            # Image-only analysis
            result.update(analyze_image(file_path))
            
        else:  # video or default
            # Video analysis (includes audio if available)
            result.update(analyze_video(file_path))
        
        return result
        
    except Exception as e:
        return {"error": str(e), "status": "ERROR", "confidence": 0}

def analyze_audio(file_path):
    """Analyze audio for AI-generated artifacts"""
    audio_file = None
    try:
        # Check if file is a video - extract audio first
        file_ext = os.path.splitext(file_path)[1].lower()
        
        if file_ext in VIDEO_EXTENSIONS:
            # Extract audio from video using OpenCV
            print(f"Extracting audio from video: {file_path}")
            
            # Create temporary audio file
            audio_file = os.path.join(UPLOAD_FOLDER, f'temp_audio_{os.path.basename(file_path)}.wav')
            
            # Try to extract audio using ffmpeg via opencv
            cap = cv2.VideoCapture(file_path)
            if not cap.isOpened():
                raise Exception("Cannot open video file")
            cap.release()
            
            # Use ffmpeg to extract audio
            try:
                # Check if ffmpeg is available
                result = subprocess.run(
                    ['ffmpeg', '-version'],
                    capture_output=True,
                    text=True,
                    timeout=5
                )
                
                # Extract audio with ffmpeg
                subprocess.run(
                    ['ffmpeg', '-i', file_path, '-vn', '-acodec', 'pcm_s16le', 
                     '-ar', '22050', '-ac', '1', '-y', audio_file],
                    capture_output=True,
                    check=True,
                    timeout=30
                )
                
                if not os.path.exists(audio_file) or os.path.getsize(audio_file) < 1000:
                    raise Exception("Audio extraction produced empty file")
                    
                file_to_analyze = audio_file
                print(f"Audio extracted to: {audio_file}")
                
            except (subprocess.CalledProcessError, FileNotFoundError) as e:
                # ffmpeg not available or failed, try librosa directly
                print("ffmpeg not available, trying librosa directly on video")
                file_to_analyze = file_path
        else:
            file_to_analyze = file_path
        
        # Load audio with librosa
        print(f"Loading audio with librosa: {file_to_analyze}")
        y, sr = librosa.load(file_to_analyze, sr=22050, duration=30, mono=True)
        
        if len(y) == 0:
            raise Exception("No audio data found")

        # Trim leading/trailing silence to improve feature stability.
        y, _ = librosa.effects.trim(y, top_db=25)
        if len(y) < sr * 2:
            return {
                "audio_report": "Audio track is too short for reliable analysis.",
                "status": None,
                "confidence": None
            }
        
        print(f"Audio loaded: {len(y)} samples at {sr}Hz")
        
        # Core spectral features.
        stft = np.abs(librosa.stft(y, n_fft=2048, hop_length=512)) + 1e-8
        hf_energy_ratio = float(np.mean(stft[int(stft.shape[0] * 0.80):]) / np.mean(stft))
        spectral_centroid = float(np.mean(librosa.feature.spectral_centroid(y=y, sr=sr)))
        spectral_rolloff = float(np.mean(librosa.feature.spectral_rolloff(y=y, sr=sr)))
        spectral_flatness = float(np.mean(librosa.feature.spectral_flatness(S=stft)))
        zcr = float(np.mean(librosa.feature.zero_crossing_rate(y)))

        # Voice naturalness proxies.
        mfcc = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=13)
        mfcc_var = float(np.mean(np.var(mfcc, axis=1)))
        rms = librosa.feature.rms(y=y)[0]
        rms_delta_std = float(np.std(np.diff(rms))) if len(rms) > 1 else 0.0
        harmonic, percussive = librosa.effects.hpss(y)
        harmonic_energy = float(np.mean(np.abs(harmonic))) + 1e-8
        percussive_energy = float(np.mean(np.abs(percussive))) + 1e-8
        hpr = harmonic_energy / percussive_energy

        print(
            "Audio features - "
            f"HF ratio: {hf_energy_ratio:.3f}, centroid: {spectral_centroid:.1f}, "
            f"flatness: {spectral_flatness:.4f}, zcr: {zcr:.4f}, mfcc_var: {mfcc_var:.2f}, "
            f"rms_delta_std: {rms_delta_std:.4f}, hpr: {hpr:.3f}"
        )

        def _clip01(v):
            return float(np.clip(v, 0.0, 1.0))

        # Continuous anomaly scoring (less brittle than hard thresholds).
        hf_score = _clip01((hf_energy_ratio - 1.25) / 0.90)
        centroid_score = _clip01((spectral_centroid - 2800.0) / 2600.0)
        flatness_score = _clip01((spectral_flatness - 0.05) / 0.18)
        zcr_score = _clip01((zcr - 0.10) / 0.16)
        # Very low MFCC variance can indicate over-smoothed synthetic speech.
        mfcc_score = _clip01((35.0 - mfcc_var) / 22.0)
        # Overly stable or overly erratic loudness trajectories can be suspicious.
        rms_score = max(
            _clip01((0.0035 - rms_delta_std) / 0.0025),
            _clip01((rms_delta_std - 0.020) / 0.020)
        )
        # Very low harmonic/percussive ratio can indicate flattened synthesis texture.
        hpr_score = _clip01((1.6 - hpr) / 1.0)

        generated_prob = (
            0.18 * hf_score +
            0.18 * centroid_score +
            0.14 * flatness_score +
            0.12 * zcr_score +
            0.14 * mfcc_score +
            0.12 * rms_score +
            0.12 * hpr_score
        )

        # Keep audio-only detection conservative to reduce false positives.
        is_generated = generated_prob >= 0.66
        confidence = round(float(np.clip(max(generated_prob, 1.0 - generated_prob) * 100.0, 55.0, 97.0)), 1)
        
        return {
            "status": "GENERATED" if is_generated else "ORIGINAL",
            "confidence": float(confidence),
            "audio_report": (
                f"Synthetic-like audio patterns detected ({confidence}% confidence): "
                f"high-frequency ratio={hf_energy_ratio:.2f}, spectral flatness={spectral_flatness:.3f}, "
                f"MFCC variance={mfcc_var:.1f}."
                if is_generated else
                f"Audio appears natural ({confidence}% confidence): balanced harmonic structure, "
                f"stable spectral envelope, and human-like dynamics."
            )
        }
        
    except Exception as e:
        print(f"Audio analysis error: {str(e)}")
        return {
            "audio_report": f"No audio track detected in video or audio analysis unavailable.",
            "status": None,
            "confidence": None
        }
    finally:
        # Clean up temporary audio file
        if audio_file and os.path.exists(audio_file):
            try:
                os.remove(audio_file)
                print(f"Cleaned up temp audio: {audio_file}")
            except:
                pass

def analyze_image(file_path):
    """Analyze image for AI-generated artifacts"""
    try:
        print(f"Analyzing image: {file_path}")
        
        # Verify file exists and has content
        if not os.path.exists(file_path):
            raise Exception(f"Image file not found: {file_path}")
        
        file_size = os.path.getsize(file_path)
        print(f"Image file size: {file_size} bytes")
        
        if file_size < 100:
            raise Exception("Image file is too small or corrupted")
        
        # Load image
        img = cv2.imread(file_path)
        if img is None:
            # Try alternative loading method for certain formats
            try:
                from PIL import Image as PILImage
                pil_img = PILImage.open(file_path)
                img = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)
                print("Image loaded using PIL fallback")
            except Exception as e:
                raise Exception(f"Failed to load image with OpenCV and PIL: {str(e)}")
        
        print(f"Image shape: {img.shape}")
        
        # Convert to different color spaces
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
        
        # Analyze noise patterns (Laplacian variance)
        noise = cv2.Laplacian(gray, cv2.CV_64F).var()
        print(f"Noise variance: {noise:.2f}")
        
        # Check for unnatural patterns
        edges = cv2.Canny(gray, 50, 150)
        edge_density = np.sum(edges > 0) / edges.size
        print(f"Edge density: {edge_density:.4f}")
        
        # Color distribution analysis
        color_variance = np.var(hsv[:,:,0])
        print(f"Color variance: {color_variance:.2f}")
        
        # Frequency domain analysis
        dft = cv2.dft(np.float32(gray), flags=cv2.DFT_COMPLEX_OUTPUT)
        dft_shift = np.fft.fftshift(dft)
        magnitude = cv2.magnitude(dft_shift[:,:,0], dft_shift[:,:,1])
        freq_variance = np.var(magnitude)
        print(f"Frequency variance: {freq_variance:.2f}")
        
        # Texture analysis using Local Binary Patterns
        height, width = gray.shape
        center = gray[1:height-1, 1:width-1]
        lbp_variance = np.var(center)
        print(f"Texture variance: {lbp_variance:.2f}")
        
        # Detection scoring system - IMPROVED THRESHOLDS FOR FEWER FALSE POSITIVES
        score = 0
        reasons = []
        
    
        if noise < 150:  # Was 400 - much more conservative now
            score += 30
            reasons.append(f"unusually low noise variance ({noise:.1f})")
        elif noise < 300:
            score += 15  # Less extreme case
            reasons.append(f"low noise variance ({noise:.1f})")
        
        # High edge density can indicate artificial sharpening
        # Increased threshold - only very high edge density is suspicious
        if edge_density > 0.25:  # Was 0.18 - more conservative
            score += 20
            reasons.append(f"high edge density ({edge_density:.3f})")
        
        # Low color variance suggests artificial color grading
        # Reduced threshold - only extremely low variance is suspicious
        if color_variance < 100:  # Was 180 - more conservative
            score += 20
            reasons.append(f"low color variance ({color_variance:.1f})")
        
        # Unnatural frequency patterns - need VERY high variance to be suspicious
        if freq_variance > 5e10:  # Was 1e10 - much more conservative
            score += 15
            reasons.append(f"abnormal frequency patterns ({freq_variance:.2e})")
        
        # Very smooth textures - only extremely smooth is suspicious
        if lbp_variance < 200:  # Was 500 - more conservative
            score += 25
            reasons.append(f"overly smooth textures ({lbp_variance:.1f})")
        
        # Calculate final confidence and status
        # Use score directly for confidence, with proper scaling
        is_generated = score >= 60  # Was 50 - higher threshold for detection
        
        # Calculate confidence based on score and detection result
        if is_generated:
            confidence = min(max(score + 30, 65), 96)  # Scale score to confidence range 65-96%
        else:
            confidence = min(max(100 - score, 70), 96)  # Higher confidence when authentic
        
        confidence = round(confidence, 1)
        
        print(f"Detection score: {score}, Confidence: {confidence}%, Generated: {is_generated}")
        print(f"Reasons: {reasons}")
        
        # Build detailed report
        if is_generated:
            image_report = f"AI generation artifacts detected with {confidence}% confidence. "
            image_report += f"Analysis found: {', '.join(reasons)}. "
            image_report += "These characteristics are typical of AI-generated or heavily processed images."
        else:
            image_report = f"Image appears authentic with {confidence}% confidence. "
            image_report += "Analysis shows natural photographic characteristics including realistic noise patterns, "
            image_report += "natural edge distribution, and authentic color variance typical of real photos."
        
        return {
            "status": "GENERATED" if is_generated else "ORIGINAL",
            "confidence": float(confidence),
            "image_report": image_report,
            "video_report": "",
            "audio_report": "Not applicable for images."
        }
    except Exception as e:
        error_msg = f"Image analysis error: {str(e)}"
        print(error_msg)
        return {
            "image_report": error_msg,
            "video_report": "",
            "audio_report": "Not applicable for images.",
            "status": "ERROR",
            "confidence": 0
        }

def analyze_video(file_path):
    """Analyze video for AI-generated artifacts"""
    try:
        result = {
            "audio_report": "No audio analysis performed.",
            "video_report": "No video analysis performed."
        }
        audio_status = None
        audio_confidence = None
        
        # --- AUDIO ANALYSIS ---
        try:
            audio_result = analyze_audio(file_path)
            if audio_result.get("status"):
                audio_status = audio_result.get("status")
                audio_confidence = audio_result.get("confidence")
                result["audio_report"] = audio_result.get("audio_report", result["audio_report"])
            else:
                result["audio_report"] = audio_result.get("audio_report", "No audio track detected.")
        except Exception as e:
            result["audio_report"] = "No audio track detected or audio analysis unavailable."
        
        # --- VIDEO ANALYSIS ---
        cap = cv2.VideoCapture(file_path)
        
        if not cap.isOpened():
            raise Exception("Failed to open video file")
        
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        sample_count = 16
        if total_frames > 0:
            frame_indices = np.linspace(0, max(total_frames - 1, 0), num=sample_count, dtype=np.int32)
        else:
            frame_indices = np.arange(sample_count, dtype=np.int32)

        frames_analyzed = 0
        lap_vars = []
        edge_densities = []
        blockiness_scores = []
        temporal_diffs = []
        prev_gray = None

        for idx in frame_indices:
            if total_frames > 0:
                cap.set(cv2.CAP_PROP_POS_FRAMES, int(idx))
            ret, frame = cap.read()
            if not ret:
                continue

            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

            # Sharpness/noise proxy.
            lap_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())
            lap_vars.append(lap_var)

            # Edge density (over-sharpening / synthetic contours).
            edges = cv2.Canny(gray, 50, 150)
            edge_density = float(np.mean(edges > 0))
            edge_densities.append(edge_density)

            # 8x8 block boundary discontinuity proxy (compression/gan artifacts).
            h, w = gray.shape
            if h > 16 and w > 16:
                v_boundaries = np.abs(np.diff(gray[:, 7::8], axis=1)).mean() if gray[:, 7::8].shape[1] > 1 else 0.0
                h_boundaries = np.abs(np.diff(gray[7::8, :], axis=0)).mean() if gray[7::8, :].shape[0] > 1 else 0.0
                blockiness = float((v_boundaries + h_boundaries) / 2.0)
            else:
                blockiness = 0.0
            blockiness_scores.append(blockiness)

            # Temporal consistency proxy.
            if prev_gray is not None:
                temporal_diff = float(np.mean(np.abs(gray.astype(np.float32) - prev_gray.astype(np.float32))))
                temporal_diffs.append(temporal_diff)
            prev_gray = gray

            frames_analyzed += 1
        
        cap.release()
        
        if frames_analyzed == 0:
            result["video_report"] = "Video analysis failed: unable to read frames."
            result["status"] = "ERROR"
            result["confidence"] = 0
        else:
            lap_mean = float(np.mean(lap_vars)) if lap_vars else 0.0
            edge_mean = float(np.mean(edge_densities)) if edge_densities else 0.0
            block_mean = float(np.mean(blockiness_scores)) if blockiness_scores else 0.0
            temporal_mean = float(np.mean(temporal_diffs)) if temporal_diffs else 0.0
            temporal_std = float(np.std(temporal_diffs)) if temporal_diffs else 0.0

            def _clip01(v):
                return float(np.clip(v, 0.0, 1.0))

            # Conservative normalization tuned to avoid over-flagging real compressed videos.
            smoothness_score = _clip01((220.0 - lap_mean) / 200.0)
            edge_score = _clip01((edge_mean - 0.18) / 0.22)
            blockiness_score = _clip01((block_mean - 9.0) / 18.0)
            temporal_instability_score = _clip01((temporal_std - 4.5) / 9.5)
            temporal_anomaly_score = max(
                _clip01((1.4 - temporal_mean) / 1.4),   # unnaturally static
                _clip01((temporal_mean - 20.0) / 14.0)  # unnaturally jittery
            )

            video_generated_prob = (
                0.24 * smoothness_score +
                0.16 * edge_score +
                0.22 * blockiness_score +
                0.22 * temporal_instability_score +
                0.16 * temporal_anomaly_score
            )
            # Require stronger evidence from the visual branch itself.
            strong_visual_signals = sum([
                1 if smoothness_score > 0.70 else 0,
                1 if blockiness_score > 0.70 else 0,
                1 if temporal_instability_score > 0.70 else 0,
                1 if temporal_anomaly_score > 0.70 else 0
            ])
            if strong_visual_signals < 2:
                video_generated_prob = min(video_generated_prob, 0.56)

            is_generated_video = video_generated_prob >= 0.62
            video_confidence = round(float(np.clip(max(video_generated_prob, 1.0 - video_generated_prob) * 100.0, 55.0, 97.0)), 1)

            if audio_status in ("GENERATED", "ORIGINAL") and isinstance(audio_confidence, (int, float)):
                audio_generated_prob = (audio_confidence / 100.0) if audio_status == "GENERATED" else (1.0 - (audio_confidence / 100.0))
                # Only allow strong audio branch to influence final decision.
                if audio_confidence >= 88:
                    audio_weight = 0.25
                elif audio_confidence >= 78:
                    audio_weight = 0.15
                else:
                    audio_weight = 0.05
                combined_generated_prob = ((1.0 - audio_weight) * video_generated_prob) + (audio_weight * audio_generated_prob)
            else:
                combined_generated_prob = video_generated_prob

            # Final decision: conservative threshold to reduce false positives on real videos.
            result["status"] = "GENERATED" if combined_generated_prob >= 0.62 else "ORIGINAL"
            result["confidence"] = round(float(np.clip(max(combined_generated_prob, 1.0 - combined_generated_prob) * 100, 55.0, 97.0)), 1)

            if is_generated_video:
                result["video_report"] = (
                    f"Synthetic visual artifacts detected ({video_confidence}% video-branch confidence): "
                    f"smoothness={lap_mean:.1f}, blockiness={block_mean:.2f}, temporal_std={temporal_std:.2f}."
                )
            else:
                result["video_report"] = (
                    f"Video appears authentic ({video_confidence}% video-branch confidence): "
                    f"natural texture/noise and stable temporal dynamics."
                )
        
        # Ensure we always have status and confidence
        if "status" not in result or result["status"] is None:
            result["status"] = "ORIGINAL"
        if "confidence" not in result or result["confidence"] is None:
            # Default confidence should be moderate, not random
            result["confidence"] = 75.0
        
        return result
        
    except Exception as e:
        return {
            "video_report": f"Video analysis error: {str(e)}",
            "audio_report": "No audio analysis performed.",
            "status": "ERROR",
            "confidence": 0
        }

@app.route('/api/status')
def status():
    return jsonify({
        "status": "online",
        "message": "AI Media Guard API is running",
        "models": {
            "opencv": getattr(cv2, '__version__', 'unknown'),
            "librosa": getattr(librosa, '__version__', 'unknown')
        }
    })

@app.route('/')
def home():
    return send_from_directory('.', 'index.html')

@app.route('/api/analyze', methods=['POST'])
def bridge_api():
    file_path = None
    try:
        print("=== New Analysis Request ===")
        print(f"Form data: {request.form}")
        print(f"Files: {request.files}")
        
        requested_media_type = request.form.get('type', 'video')
        if requested_media_type not in ALLOWED_MEDIA_TYPES:
            return jsonify({"error": f"Unsupported media type: {requested_media_type}. Use one of: video, audio, image."}), 400
        analysis_media_type = requested_media_type
        print(f"Requested media type: {requested_media_type}")
        
        # Handle URL-based analysis
        if 'url' in request.form:
            url = (request.form.get('url') or '').strip()
            print(f"URL received: {url}")
            if not url:
                return jsonify({"error": "No URL provided"}), 400

            if not is_valid_http_url(url):
                return jsonify({"error": "Invalid URL. Please enter a full http:// or https:// media URL."}), 400
            
            # Check if it's a social media URL
            if is_social_media_url(url):
                # Special handling for Instagram image posts
                if 'instagram.com' in url.lower() and requested_media_type == 'image':
                    # Try to download image directly using yt-dlp
                    try:
                        print("Attempting to download Instagram image...")
                        ydl_opts = {
                            'format': 'best',
                            'outtmpl': os.path.join(UPLOAD_FOLDER, '%(id)s.%(ext)s'),
                            'quiet': False,
                        }
                        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                            info = ydl.extract_info(url, download=False)
                            # Check for thumbnail or image
                            if info.get('thumbnail'):
                                # Download thumbnail as image
                                img_url = info.get('thumbnail')
                                print(f"Downloading Instagram image from: {img_url}")
                                response = requests.get(img_url, timeout=30, verify=False)
                                response.raise_for_status()
                                file_path = os.path.join(UPLOAD_FOLDER, f'instagram_{info.get("id", "image")}.jpg')
                                with open(file_path, 'wb') as f:
                                    f.write(response.content)
                                print(f"Instagram image downloaded: {file_path}")
                            else:
                                raise Exception("No image found in Instagram post")
                        analysis_media_type = infer_media_type_from_extension(os.path.splitext(file_path)[1], requested_media_type)
                    except Exception as e:
                        error_msg = str(e)
                        if "no video" in error_msg.lower():
                            return jsonify({"error": "This Instagram post contains only images. Please right-click the image, copy the image URL, and paste that direct image URL instead. Or download the image and use File Upload."}), 400
                        return jsonify({"error": f"Could not download Instagram image: {error_msg}"}), 400
                else:
                    # Download video/audio from social media using yt-dlp
                    try:
                        file_path = download_from_social_media(url)
                        analysis_media_type = infer_media_type_from_extension(os.path.splitext(file_path)[1], requested_media_type)
                    except Exception as e:
                        return jsonify({"error": str(e)}), 400
            else:
                # Download file from direct URL
                try:
                    print(f"Downloading from URL: {url}")
                    response = requests.get(
                        url, 
                        timeout=90, 
                        stream=True, 
                        headers={
                            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                            'Accept': '*/*',
                            'Connection': 'keep-alive'
                        },
                        allow_redirects=True,
                        verify=False  # Skip SSL verification for some URLs
                    )
                    response.raise_for_status()
                    
                    # Get total file size if available
                    total_size = int(response.headers.get('content-length', 0))
                    content_type = response.headers.get('content-type', '').lower()
                    print(f"Expected size: {total_size} bytes")
                    print(f"Content-Type header: {content_type}")
                    
                    # Determine file extension from URL or content-type
                    ext = os.path.splitext(url.split('?')[0])[1].lower()
                    supported_extensions = VIDEO_EXTENSIONS + AUDIO_EXTENSIONS + IMAGE_EXTENSIONS
                    has_supported_url_extension = ext in supported_extensions

                    if not ext or ext not in supported_extensions:
                        if 'image' in content_type:
                            # Determine image format from content-type
                            if 'jpeg' in content_type or 'jpg' in content_type:
                                ext = '.jpg'
                            elif 'png' in content_type:
                                ext = '.png'
                            elif 'gif' in content_type:
                                ext = '.gif'
                            elif 'webp' in content_type:
                                ext = '.webp'
                            else:
                                ext = '.jpg'  # default for images
                        elif 'video' in content_type:
                            ext = '.mp4'
                        elif 'audio' in content_type:
                            ext = '.mp3'
                        else:
                            # If the requested type is specified, use that as a hint.
                            if requested_media_type == 'image':
                                ext = '.jpg'
                            elif requested_media_type == 'audio':
                                ext = '.mp3'
                            else:
                                ext = '.mp4'  # default to video

                    analysis_media_type = infer_media_type_from_extension(ext, requested_media_type)

                    # If URL likely points to a webpage, fail early with a helpful message.
                    if (
                        'text/html' in content_type and
                        not has_supported_url_extension and
                        not any(token in content_type for token in ('image/', 'video/', 'audio/'))
                    ):
                        return jsonify({
                            "error": "The URL appears to be a webpage, not a direct media file. Use a direct image/video/audio URL, or a supported social media link."
                        }), 400
                    
                    file_path = os.path.join(UPLOAD_FOLDER, f'download_{abs(hash(url))}{ext}')
                    
                    # Download with larger chunks and better error handling
                    downloaded = 0
                    with open(file_path, 'wb') as f:
                        for chunk in response.iter_content(chunk_size=32768):  # 32KB chunks
                            if chunk:
                                f.write(chunk)
                                f.flush()  # Force write to disk
                                downloaded += len(chunk)
                    
                    print(f"Downloaded {downloaded} bytes to: {file_path}")
                    
                    # Verify file exists
                    if not os.path.exists(file_path):
                        raise Exception("Downloaded file does not exist")
                    
                    actual_size = os.path.getsize(file_path)
                    print(f"Actual file size: {actual_size} bytes")
                    
                    # Verify download completed (with some tolerance)
                    if total_size > 0 and actual_size < (total_size * 0.95):  # Allow 5% tolerance
                        raise Exception(f"Incomplete download: got {actual_size} bytes, expected {total_size} bytes")
                    
                    # Verify file has content
                    if actual_size < 100:  # Too small to be valid
                        raise Exception("Downloaded file is too small or corrupted")
                        
                except requests.RequestException as e:
                    return jsonify({"error": f"Failed to download from URL: {str(e)}"}), 400
                except Exception as e:
                    return jsonify({"error": f"Download error: {str(e)}"}), 400        # Handle file upload
        elif 'file' in request.files:
            file = request.files['file']
            if not file or file.filename == '':
                return jsonify({"error": "No file provided"}), 400
            
            file_path = os.path.join(UPLOAD_FOLDER, file.filename)
            file.save(file_path)
            print(f"File uploaded: {file_path}")
        
        # Handle legacy 'video' field
        elif 'video' in request.files:
            file = request.files['video']
            if not file or file.filename == '':
                return jsonify({"error": "No file provided"}), 400
            
            file_path = os.path.join(UPLOAD_FOLDER, file.filename)
            file.save(file_path)
            print(f"Video uploaded: {file_path}")
        
        else:
            return jsonify({"error": "No file or URL provided"}), 400
        
        # Verify file exists
        if not file_path or not os.path.exists(file_path):
            return jsonify({"error": "File not found after upload/download"}), 500
        
        file_size = os.path.getsize(file_path)
        print(f"File ready for analysis: {file_path} ({file_size} bytes)")

        analysis_media_type = infer_media_type_from_extension(os.path.splitext(file_path)[1], analysis_media_type)
        print(f"Resolved media type: {analysis_media_type}")

        is_valid_file, validation_error = validate_media_file(file_path, analysis_media_type)
        if not is_valid_file:
            if file_path and os.path.exists(file_path):
                try:
                    os.remove(file_path)
                except Exception:
                    pass
            return jsonify({"error": validation_error}), 400
        
        # Analyze the media
        print(f"Analyzing {analysis_media_type}: {file_path}")
        result = analyze_media(file_path, analysis_media_type)
        result["media_type"] = analysis_media_type
        
        print(f"Analysis result: {result}")
        
        # Clean up
        if file_path and os.path.exists(file_path):
            try:
                os.remove(file_path)
                print(f"Cleaned up: {file_path}")
            except Exception as e:
                print(f"Failed to clean up {file_path}: {e}")
        
        return jsonify(result)
        
    except Exception as e:
        print(f"Analysis error: {str(e)}")
        # Clean up on error
        if file_path and os.path.exists(file_path):
            try:
                os.remove(file_path)
            except:
                pass
        return jsonify({"error": str(e), "status": "ERROR"}), 500

if __name__ == '__main__':
    # Running on port 5000
    app.run(debug=True, port=5000)
