from flask import Flask, render_template, request, jsonify, send_file
import requests
import os
import tempfile
from urllib.parse import quote
import re

app = Flask(__name__)

def download_tiktok_video(url):
    """Download TikTok video without watermark"""
    # Clean the URL
    url = url.strip()
    
    # Validate TikTok URL
    if not re.match(r'https?://(www\.)?(tiktok\.com|vm\.tiktok\.com)', url):
        return None, "Invalid TikTok URL"
    
    # Use multiple API services as fallback
    api_services = [
        f"https://www.tikwm.com/api/?url={quote(url)}",
        f"https://tikdown.org/api?url={quote(url)}",
        f"https://api.tikmate.app/api/lookup?url={quote(url)}"
    ]
    
    for api_url in api_services:
        try:
            response = requests.get(api_url, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            # Different APIs return different response structures
            video_url = None
            if data.get("data") and data["data"].get("play"):
                video_url = data['data']['play']
            elif data.get("video"):
                video_url = data['video']
            elif data.get("url"):
                video_url = data['url']
            
            if video_url:
                # Download the video
                video_response = requests.get(video_url, timeout=30)
                video_response.raise_for_status()
                return video_response.content, None
                
        except Exception as e:
            continue
    
    return None, "All download methods failed. TikTok may have changed their API."

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/download', methods=['POST'])
def download():
    try:
        data = request.get_json()
        url = data.get('url', '').strip()
        
        if not url:
            return jsonify({'error': 'Please provide a TikTok URL'}), 400
        
        video_content, error = download_tiktok_video(url)
        
        if error:
            return jsonify({'error': error}), 400
        
        # Save to temporary file
        temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.mp4')
        temp_file.write(video_content)
        temp_file.close()
        
        return jsonify({
            'success': True,
            'message': 'Video downloaded successfully!',
            'download_url': f'/download_file/{os.path.basename(temp_file.name)}'
        })
        
    except Exception as e:
        return jsonify({'error': f'An error occurred: {str(e)}'}), 500

@app.route('/download_file/<filename>')
def download_file(filename):
    file_path = os.path.join(tempfile.gettempdir(), filename)
    if os.path.exists(file_path):
        return send_file(file_path, as_attachment=True, download_name='tiktok_video.mp4')
    else:
        return "File not found", 404

if __name__ == '__main__':
    app.run(debug=True)