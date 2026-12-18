#!/bin/bash
set -e

# === FILL THESE 6 VALUES BEFORE PASTING INTO EC2 USER DATA (NEVER COMMIT FILLED VALUES TO GITHUB) ===
RDS_ENDPOINT="<RDS_ENDPOINT>"
RDS_PASSWORD="<RDS_PASSWORD>"
EFS_ID="<EFS_ID>"
GITHUB_USERNAME="<GITHUB_USERNAME>"
ROLLNO="<ROLLNO>"
YOUR_NAME="<YOUR_NAME>"
# ===================================================================================================

dnf update -y
dnf install -y python3 python3-pip amazon-efs-utils tar gzip

# Mount EFS and persist across reboots
mkdir -p /mnt/efs
mount -t efs -o defaults "${EFS_ID}:/" /mnt/efs || mount -t nfs4 -o nfsvers=4.1,rsize=1048576,wsize=1048576,hard,timeo=600,retrans=2,noresvport "${EFS_ID}.efs.ap-south-1.amazonaws.com:/" /mnt/efs
if ! grep -q "${EFS_ID}:/" /etc/fstab; then
  echo "${EFS_ID}:/ /mnt/efs efs _netdev 0 0" >> /etc/fstab
fi
mkdir -p /mnt/efs/uploads
chmod 777 /mnt/efs/uploads

# Download app from public GitHub repo (branch main)
mkdir -p /opt/campusconnect /tmp/repo
curl -fsSL "https://github.com/${GITHUB_USERNAME}/aws-campusconnect-2tier-${ROLLNO}/archive/refs/heads/main.tar.gz" -o /tmp/repo.tar.gz
tar -xzf /tmp/repo.tar.gz -C /tmp/repo --strip-components=1
cp -r /tmp/repo/app/* /opt/campusconnect/
pip3 install -r /opt/campusconnect/requirements.txt

# Environment file and systemd service so app survives reboot
cat <<EOF >/etc/campusconnect.env
RDS_HOST=${RDS_ENDPOINT}
RDS_USER=admin
RDS_PASSWORD=${RDS_PASSWORD}
RDS_DB=studentdb
EFS_MOUNT=/mnt/efs
STUDENT_NAME=${YOUR_NAME}
ROLLNO=${ROLLNO}
EOF
chmod 600 /etc/campusconnect.env

cat <<EOF >/etc/systemd/system/campusconnect.service
[Unit]
Description=CampusConnect Flask Web App
After=network-online.target remote-fs.target
Wants=network-online.target

[Service]
EnvironmentFile=/etc/campusconnect.env
WorkingDirectory=/opt/campusconnect
ExecStart=/usr/bin/python3 /opt/campusconnect/app.py
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable --now campusconnect
