#!/bin/bash
# Sets up Jenkins + Docker on an Ubuntu 24.04 EC2 instance.
# Run once after SSH-ing in:  bash ec2-setup.sh
set -e

echo "==> Updating packages"
sudo apt-get update -y
sudo apt-get upgrade -y

echo "==> Installing Java 21 (required by Jenkins), git and curl"
sudo apt-get install -y fontconfig openjdk-21-jre git curl

echo "==> Adding the Jenkins LTS repository (2026 signing key)"
sudo mkdir -p /etc/apt/keyrings
sudo wget -O /etc/apt/keyrings/jenkins-keyring.asc \
    https://pkg.jenkins.io/debian-stable/jenkins.io-2026.key
echo "deb [signed-by=/etc/apt/keyrings/jenkins-keyring.asc] https://pkg.jenkins.io/debian-stable binary/" \
    | sudo tee /etc/apt/sources.list.d/jenkins.list > /dev/null

echo "==> Installing Jenkins"
sudo apt-get update -y
sudo apt-get install -y jenkins

echo "==> Installing Docker"
sudo apt-get install -y docker.io
sudo systemctl enable --now docker

echo "==> Letting the jenkins user run docker"
sudo usermod -aG docker jenkins
sudo usermod -aG docker ubuntu

sudo systemctl enable jenkins
sudo systemctl restart jenkins

echo "==> Versions"
java -version
docker --version
jenkins --version || true

echo ""
echo "Jenkins is running on port 8080."
echo "Initial admin password:"
sudo cat /var/lib/jenkins/secrets/initialAdminPassword
