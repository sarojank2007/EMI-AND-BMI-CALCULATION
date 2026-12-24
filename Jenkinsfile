pipeline {
    agent any

    environment {
        IMAGE_NAME = 'emi-bmi-calculator'
        CONTAINER_NAME = 'emi-bmi-calculator'
        HOST_PORT = '8081'
        CONTAINER_PORT = '8081'
    }

    stages {

        stage('GitHub Checkout') {
            steps {
                git branch: 'main',
                    url: 'https://github.com/sarojank2007/EMI-AND-BMI-CALCULATION.git'
            }
        }

        stage('Check Project Files') {
            steps {
                sh '''
                    echo "Checking project files..."
                    ls -la
                    test -f Dockerfile
                    test -f app.py
                    test -f requirements.txt
                '''
            }
        }

        stage('Check Docker') {
            steps {
                sh '''
                    docker --version
                    docker ps
                '''
            }
        }

        stage('Build Docker Image') {
            steps {
                sh '''
                    docker build -t ${IMAGE_NAME}:latest .
                '''
            }
        }

        stage('Stop Existing Container') {
            steps {
                sh '''
                    docker stop ${CONTAINER_NAME} || true
                    docker rm ${CONTAINER_NAME} || true
                '''
            }
        }

        stage('Deploy Application') {
            steps {
                sh '''
                    docker run -d \
                    --name ${CONTAINER_NAME} \
                    --restart unless-stopped \
                    -p ${HOST_PORT}:${CONTAINER_PORT} \
                    ${IMAGE_NAME}:latest
                '''
            }
        }

        stage('Verify Deployment') {
            steps {
                sh '''
                    echo "Checking container..."
                    docker ps

                    sleep 10

                    docker logs ${CONTAINER_NAME}

                    curl -f http://localhost:${HOST_PORT}/health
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

        always {
            echo 'Pipeline execution completed.'
        }
    }
}
