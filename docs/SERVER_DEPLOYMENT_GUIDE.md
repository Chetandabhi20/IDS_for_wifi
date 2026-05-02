# Proper Server Deployment Guide (AWS EC2 / VPS)

This guide provides the complete, industry-standard steps to deploy the Wi-Fi IDS Dashboard onto a Linux cloud server (like AWS EC2 Free Tier) using the proper file structure, `wsgi.py`, `requirements.txt`, and a `systemd` service for 24/7 reliability.

## 1. Cloud Server Setup (AWS EC2)

1. Launch an **Ubuntu 22.04 LTS** or **24.04 LTS** instance (e.g., `t2.micro` on Amazon AWS).
2. Download your Private Key file (e.g., `aws-key.pem`).
3. Ensure your server's **Security Group / Firewall** allows inbound ports:
   - **Port 22** (SSH)
   - **Port 5000** (Flask API / Dashboard)
   - *(Optional: Port 80/443 if you plan to use Nginx in the future)*

## 2. Secure Your Key & Upload the Project

On your local Windows machine, open Command Prompt or PowerShell.

First, fix your key permissions (mandatory for Windows SSH):
```cmd
icacls "C:\path\to\aws-key.pem" /inheritance:r
icacls "C:\path\to\aws-key.pem" /grant:r "%username%":"(R)"
```

Upload your project folder to your server:
```cmd
scp -i "C:\path\to\aws-key.pem" -r "c:\Users\cheta\Desktop\wifi_ids_mark2" ubuntu@YOUR_SERVER_IP:~/wifi_ids_mark2
```

## 3. Server Environment Config

Now, securely log into your server:
```cmd
ssh -i "C:\path\to\aws-key.pem" ubuntu@YOUR_SERVER_IP
```

Inside your Ubuntu Server, configure Python, your virtual environment, and install your required dependencies:
```bash
# Update Ubuntu 
sudo apt update && sudo apt upgrade -y
sudo apt install python3-pip python3-venv git -y

# Enter your project directory
cd ~/wifi_ids_mark2

# Create and activate a Virtual Environment
python3 -m venv .venv
source .venv/bin/activate

# Install the exact dependencies using the requirements file
pip install -r requirements.txt
```

## 4. Setup Environment Variables (.env)

You need to establish your secure password so your local PC can talk to the cloud server safely.

```bash
# Copy the example environment file to create your real one
cp .env.example .env

# Edit the .env file to set your password
nano .env
```
*(In `nano`, change `your-secure-password-here` to a real password. Press `Ctrl+X`, then `Y`, then `Enter` to save).*

## 5. Create a SystemD Background Service

Instead of running the server manually where it might crash on server reboot, we will set up a reliable Linux `systemd` service. This ensures the Web Dashboard always runs 24/7 and automatically restarts if the server reboots.

Run this command to create a service file:
```bash
sudo nano /etc/systemd/system/wifi-ids.service
```

Paste the following configuration completely:
```ini
[Unit]
Description=Gunicorn instance to serve Wi-Fi IDS Dashboard
After=network.target

[Service]
User=ubuntu
Group=www-data
WorkingDirectory=/home/ubuntu/wifi_ids_mark2
Environment="PATH=/home/ubuntu/wifi_ids_mark2/.venv/bin"
EnvironmentFile=/home/ubuntu/wifi_ids_mark2/.env
ExecStart=/home/ubuntu/wifi_ids_mark2/.venv/bin/gunicorn --workers 1 --bind 0.0.0.0:5000 wsgi:app

[Install]
WantedBy=multi-user.target
```
*(Press `Ctrl+X`, `Y`, `Enter` to save).*

Enable and start your new permanent service:
```bash
sudo systemctl daemon-reload
sudo systemctl start wifi-ids
sudo systemctl enable wifi-ids
```

Check to make sure it's running smoothly:
```bash
sudo systemctl status wifi-ids
```

## 6. Start the Local Hardware Forwarder

Now that your Cloud Web Server is permanently running, go to your **local Windows PC** where the ESP32 is plugged in. 

Open a local Command Prompt:
```cmd
cd "c:\Users\cheta\Desktop\wifi_ids_mark2"

# Set your secret password (MUST MATCH what you wrote in the .env file!)
set IDS_API_SECRET=your-real-password-here

# Start the forwarder pointing to your server's IP
python local_forwarder.py COM3 http://YOUR_SERVER_IP:5000/api/ingest
```

**Congratulations!** 
You can now access your live dashboard from anywhere in the world by navigating to:
**`http://YOUR_SERVER_IP:5000`**
