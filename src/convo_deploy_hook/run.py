from flask import Flask, request, jsonify
import subprocess
import logging
import requests
from dotenv import load_dotenv
import os

load_dotenv(override=True)

app = Flask(__name__)
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
DISCORD_WEBHOOK_URL = os.getenv("DISCORD_WEBHOOK_URL")

@app.route('/build-convo-frontend-dev', methods=['POST'])
def build_frontend():
    data = request.get_json()
    
    # Check if the branch is 'dev'
    if data.get('ref') == 'refs/heads/dev':            
        try:
            # Run the command to pull code, install, and then build
            result = subprocess.run(
                ["sh", "-c", "cd /code && git pull origin dev && npm i && npm run build"],
                capture_output=True,
                text=True,
                timeout=900  # 15 minutes timeout
            )
            
            # Log any stderr as info since it might contain warnings
            if result.stderr:
                logger.info(f"Command stderr: {result.stderr}")
                
            # Manually check return code
            if result.returncode != 0:
                logger.error(f"Build failed with code {result.returncode}")
                return handle_build_failure(result)
            
            return handle_build_success(result)
                
        except subprocess.TimeoutExpired:
            logger.error("Build process timed out after 15 minutes")
            return jsonify({
                "error": "Build timed out",
                "message": "The build process took longer than 15 minutes to complete"
            }), 504
        except Exception as e:
            logger.error(f"Unexpected error during build: {str(e)}")
            return jsonify({
                "error": "Build failed",
                "message": str(e)
            }), 500
            
    return jsonify({"message": "Not the dev branch"}), 400

def handle_build_failure(result):
    try:
        discord_response = requests.post(
            url=DISCORD_WEBHOOK_URL,
            headers={"Content-Type": "application/json"},
            json={
                "embeds": [{
                    "title": "Frontend (dev) deployment failed!",
                    "description": f"```\nError: {result.stderr}\nOutput: {result.stdout}\nExit code: {result.returncode}\n```",
                    "color": 0xFF0000
                }]
            },
            timeout=5
        )
        logger.info(f"Discord webhook response: {discord_response.status_code}")
        if discord_response.status_code != 204:
            logger.error(f"Discord webhook failed: {discord_response.text}")
    except Exception as e:
        logger.error(f"Failed to send Discord notification: {str(e)}")

    return jsonify({
        "error": "Build failed",
        "stderr": result.stderr,
        "stdout": result.stdout,
        "exit_code": result.returncode
    }), 500

def handle_build_success(result):
    try:
        discord_response = requests.post(
            url=DISCORD_WEBHOOK_URL,
            headers={"Content-Type": "application/json"},
            json={
                "embeds": [{
                    "title": "Frontend (dev) deployment success!",
                    "color": 0x00FF00
                }]
            },
            timeout=5
        )
        logger.info(f"Discord webhook response: {discord_response.status_code}")
        if discord_response.status_code != 204:
            logger.error(f"Discord webhook failed: {discord_response.text}")
    except Exception as e:
        logger.error(f"Failed to send Discord notification: {str(e)}")

    logger.info(f"Build output: {result.stdout}")
    return jsonify({
        "message": "Deployment completed",
        "output": result.stdout
    }), 200

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)