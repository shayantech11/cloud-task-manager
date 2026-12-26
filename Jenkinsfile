pipeline {
    agent {
        label 'cloud-windows-agent'
    }

    options {
        skipDefaultCheckout(true)
        disableConcurrentBuilds()
        timeout(time: 30, unit: 'MINUTES')
        buildDiscarder(logRotator(numToKeepStr: '10'))
    }

    triggers {
        pollSCM('H/2 * * * *')
    }

    environment {
        IMAGE_NAME = 'shayan8351/cloud-task-manager'
        WEBAPP_NAME = 'shayan-task-manager'
        RESOURCE_GROUP = 'rg-task-manager'
        CONTAINER_NAME = 'main'
        TEST_CONTAINER = "task-manager-test-${BUILD_NUMBER}"
        IMAGE_TAG = "jenkins-${BUILD_NUMBER}"
    }

    stages {

        stage('1. Checkout') {
            steps {
                echo 'Checking out source code from GitHub'

                deleteDir()
                checkout scm

                bat '''
                    @echo off
                    git log -1 --oneline
                    docker --version
                    call az version
                '''
            }
        }

        stage('2. Dependency Installation') {
            steps {
                echo 'Installing Python dependencies'

                powershell '''
                    $ErrorActionPreference = "Stop"

                    docker run -d --name $env:TEST_CONTAINER `
                        -w /app python:3.13-slim sleep infinity

                    if ($LASTEXITCODE -ne 0) {
                        throw "Test container creation failed"
                    }

                    docker cp . "$($env:TEST_CONTAINER):/app"

                    if ($LASTEXITCODE -ne 0) {
                        throw "Source code copy failed"
                    }

                    docker exec $env:TEST_CONTAINER `
                        python -m pip install -r requirements.txt

                    if ($LASTEXITCODE -ne 0) {
                        throw "Dependency installation failed"
                    }
                '''
            }
        }

        stage('3. Build') {
            steps {
                echo 'Validating Flask application'

                bat '''
                    @echo off
                    docker exec %TEST_CONTAINER% python -c "from app import create_app; create_app({'SQLALCHEMY_DATABASE_URI': 'sqlite:///:memory:'}); print('Build successful')"
                '''
            }
        }

        stage('4. Automated Tests') {
            steps {
                echo 'Running automated tests'

                bat '''
                    @echo off
                    docker exec %TEST_CONTAINER% python -m pytest -v
                '''
            }
        }

        stage('5. Docker Build') {
            steps {
                echo 'Building Docker image'

                bat '''
                    @echo off
                    docker build -t %IMAGE_NAME%:%IMAGE_TAG% .
                '''
            }
        }

        stage('6. Image Publishing') {
            steps {
                echo 'Publishing image to Docker Hub'

                withCredentials([
                    usernamePassword(
                        credentialsId: 'dockerhub-credentials',
                        usernameVariable: 'DOCKER_USER',
                        passwordVariable: 'DOCKER_TOKEN'
                    )
                ]) {
                    powershell '''
                        $ErrorActionPreference = "Stop"

                        $config = Join-Path $env:TEMP ([guid]::NewGuid().ToString())
                        New-Item -ItemType Directory -Path $config | Out-Null

                        try {
                            $env:DOCKER_TOKEN | docker --config $config login `
                                --username $env:DOCKER_USER `
                                --password-stdin

                            if ($LASTEXITCODE -ne 0) {
                                throw "Docker Hub login failed"
                            }

                            docker --config $config push "$($env:IMAGE_NAME):$($env:IMAGE_TAG)"

                            if ($LASTEXITCODE -ne 0) {
                                throw "Docker image push failed"
                            }
                        }
                        finally {
                            docker --config $config logout | Out-Null
                            Remove-Item $config -Recurse -Force -ErrorAction SilentlyContinue
                        }
                    '''
                }
            }
        }

        stage('7. Deploy to Azure') {
            steps {
                echo 'Deploying application to Azure App Service'

                withCredentials([
                    usernamePassword(
                        credentialsId: 'azure-jenkins',
                        usernameVariable: 'AZURE_CLIENT_ID',
                        passwordVariable: 'AZURE_CLIENT_SECRET'
                    ),
                    string(
                        credentialsId: 'azure-tenant-id',
                        variable: 'AZURE_TENANT_ID'
                    ),
                    string(
                        credentialsId: 'azure-subscription-id',
                        variable: 'AZURE_SUBSCRIPTION_ID'
                    )
                ]) {
                    powershell '''
                        $ErrorActionPreference = "Stop"

                        $env:AZURE_CONFIG_DIR = Join-Path $env:TEMP ([guid]::NewGuid().ToString())

                        try {
                            az login --service-principal `
                                --username $env:AZURE_CLIENT_ID `
                                --password $env:AZURE_CLIENT_SECRET `
                                --tenant $env:AZURE_TENANT_ID `
                                --output none

                            if ($LASTEXITCODE -ne 0) {
                                throw "Azure authentication failed"
                            }

                            az account set --subscription $env:AZURE_SUBSCRIPTION_ID

                            if ($LASTEXITCODE -ne 0) {
                                throw "Subscription selection failed"
                            }

                            $image = "docker.io/$($env:IMAGE_NAME):$($env:IMAGE_TAG)"

                            az webapp sitecontainers update `
                                --name $env:WEBAPP_NAME `
                                --resource-group $env:RESOURCE_GROUP `
                                --container-name $env:CONTAINER_NAME `
                                --image $image `
                                --output none

                            if ($LASTEXITCODE -ne 0) {
                                throw "Azure deployment failed"
                            }

                            $hostname = az webapp show `
                                --name $env:WEBAPP_NAME `
                                --resource-group $env:RESOURCE_GROUP `
                                --query defaultHostName `
                                --output tsv

                            if ($LASTEXITCODE -ne 0 -or !$hostname) {
                                throw "Cannot retrieve Azure hostname"
                            }

                            Set-Content -Path azure-hostname.txt `
                                -Value $hostname -Encoding ASCII

                            Write-Host "Azure deployment command successful"
                        }
                        finally {
                            Remove-Item $env:AZURE_CONFIG_DIR `
                                -Recurse -Force -ErrorAction SilentlyContinue
                        }
                    '''
                }
            }
        }

        stage('8. Verification') {
            steps {
                echo 'Verifying application health'

                powershell '''
                    $hostname = (Get-Content azure-hostname.txt -Raw).Trim()
                    $url = "https://$hostname/health"

                    Write-Host "Checking $url"

                    Start-Sleep -Seconds 30

                    for ($i = 1; $i -le 20; $i++) {
                        try {
                            $response = Invoke-RestMethod `
                                -Uri $url `
                                -TimeoutSec 15 `
                                -ErrorAction Stop

                            if ($response.status -eq "ok") {
                                Write-Host "Application is healthy"
                                Write-Host "Website: https://$hostname"
                                exit 0
                            }
                        }
                        catch {
                            Write-Host "Application is starting"
                        }

                        Write-Host "Health check attempt $i of 20"
                        Start-Sleep -Seconds 10
                    }

                    throw "Application health verification failed"
                '''
            }
        }
    }

    post {
        always {
            bat '''
                @echo off
                docker rm -f %TEST_CONTAINER% >nul 2>&1
                exit /b 0
            '''
        }

        success {
            echo 'CI/CD pipeline completed successfully!'
            echo "Docker image: ${IMAGE_NAME}:${IMAGE_TAG}"
            echo 'Azure application health check passed!'
        }

        failure {
            echo 'Pipeline failed. Check Console Output for details.'
        }
    }
}
