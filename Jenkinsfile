pipeline {
    agent any

    stages {

        stage('GitHub Checkout') {
            steps {
                git branch: 'main',
                    url: 'https://github.com/sarojank2007/EMI-AND-BMI-CALCULATION.git'
            }
        }

        stage('Check Project Files') {
            steps {
                sh 'ls -la'
            }
        }

        stage('Build Docker Image') {
            steps {
                sh '''
                docker build -t emi-bmi-calculator:latest .
                '''
            }
        }

        stage('Stop Existing Container') {
            steps {
                sh '''
                docker stop emi-bmi-calculator || true
                docker rm emi-bmi-calculator || true
                '''
            }
        }

        stage('Deploy Application') {
            steps {
                sh '''
                docker run -d \
                --name emi-bmi-calculator \
                --restart unless-stopped \
                -p 8081:8081 \
                emi-bmi-calculator:latest
                '''
            }
        }

        stage('Verify Deployment') {
            steps {
                sh '''
                docker ps
                sleep 5
                curl -f http://localhost:8081/health
                '''
            }
        }
    }

    post {
        success {
            echo 'EMI/BMI Calculator deployed successfully!'
        }

        failure {
            echo 'Deployment failed. Check Jenkins console output.'
        }
    }
}
