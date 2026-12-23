pipeline {
    agent any
    stages {
        stage('Checkout') {
            steps { checkout scm }
        }
        stage('Build Docker Image') {
            steps { sh 'docker build -t emi-bmi-calculator:latest .' }
        }
        stage('Deploy Container') {
            steps {
                sh '''
                docker stop emi-bmi-calculator || true
                docker rm emi-bmi-calculator || true
                docker run -d --name emi-bmi-calculator --restart unless-stopped -p 8000:8000 emi-bmi-calculator:latest
                '''
            }
        }
    }
}
