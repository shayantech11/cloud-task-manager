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
        DOCKER_USERNAME = 'shayan8351'
        WEBAPP_NAME = 'shayan-task-manager'
        RESOURCE_GROUP = 'rg-task-manager'
        CONTAINER_NAME = 'main'
        TEST_CONTAINER = "task-manager-test-${BUILD_NUMBER}"
        IMAGE_TAG = "jenkins-${BUILD_NUMBER}"
    }

    stages {

        // ========================================
        // STAGE 1: CHECKOUT
        // ========================================

        stage('1. Checkout') {
            steps {
                echo 'Checking out source code from GitHub'

                deleteDir()
                checkout scm

                bat '''
                    @echo off

                    git log -1 --oneline
                    if errorlevel 1 exit /b 1

                    docker --version
                    if errorlevel 1 exit /b 1

                    call az version
                    if errorlevel 1 exit /b 1
                '''
            }
        }

        // ========================================
        // STAGE 2: DEPENDENCY INSTALLATION
        // ========================================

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
                        python -m pip install `
                        --disable-pip-version-check `
                        --root-user-action=ignore `
                        -r requirements.txt

                    if ($LASTEXITCODE -ne 0) {
                        throw "Dependency installation failed"
                    }

                    Write-Host "Dependencies installed successfully"
                '''
            }
        }

        // ========================================
        // STAGE 3: BUILD
        // ========================================

        stage('3. Build') {
            steps {
                echo 'Validating Flask application'

                bat '''
                    @echo off

                    docker exec %TEST_CONTAINER% python -c "from app import create_app; create_app({'SQLALCHEMY_DATABASE_URI': 'sqlite:///:memory:'}); print('Build successful')"
                '''
            }
        }

        // ========================================
        // STAGE 4: AUTOMATED TESTING
        // ========================================

        stage('4. Automated Tests') {
            steps {
                echo 'Running automated tests using pytest'

                bat '''
                    @echo off

                    docker exec %TEST_CONTAINER% python -m pytest -v
                '''
            }
        }

        // ========================================
        // STAGE 5: DOCKER BUILD
        // ========================================

        stage('5. Docker Build') {
            steps {
                echo 'Building Docker image'

                bat '''
                    @echo off

                    docker build -t %IMAGE_NAME%:%IMAGE_TAG% .
                '''

                echo 'Docker image built successfully'
            }
        }

        // ========================================
        // STAGE 6: DOCKER HUB IMAGE PUBLISHING
        // USING NEW SECRET TEXT CREDENTIAL
        // ========================================

        stage('6. Image Publishing') {
            steps {
                echo 'Publishing Docker image to Docker Hub'

                withCredentials([
                    string(
                        credentialsId: 'dockerhub-token-v2',
                        variable: 'DOCKERHUB_PAT'
                    )
                ]) {
                    powershell '''
                        $ErrorActionPreference = "Stop"

                        $OutputEncoding = [System.Text.UTF8Encoding]::new($false)

                        $username = $env:DOCKER_USERNAME
                        $token = $env:DOCKERHUB_PAT
                        $image = "$($env:IMAGE_NAME):$($env:IMAGE_TAG)"

                        if ([string]::IsNullOrWhiteSpace($token)) {
                            throw "Docker Hub token is missing"
                        }

                        $token = $token.Trim()

                        Write-Host "Docker Hub credential loaded"
                        Write-Host "Username: $username"
                        Write-Host "Authenticating with Docker Hub..."

                        $token | docker login `
                            --username $username `
                            --password-stdin

                        if ($LASTEXITCODE -ne 0) {
                            throw "Docker Hub authentication failed"
                        }

                        Write-Host "Docker Hub login successful"

                        Write-Host "Pushing Docker image: $image"

                        docker push $image

                        if ($LASTEXITCODE -ne 0) {
                            throw "Docker image push failed"
                        }

                        Write-Host "Docker image published successfully"
                    '''
                }
            }
        }

        // ========================================
        // STAGE 7: DEPLOYMENT TO MICROSOFT AZURE
        // ========================================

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

                        $env:AZURE_CONFIG_DIR = Join-Path `
                            $env:TEMP ([guid]::NewGuid().ToString())

                        try {
                            Write-Host "Authenticating with Microsoft Azure..."

                            az login --service-principal `
                                --username $env:AZURE_CLIENT_ID `
                                --password $env:AZURE_CLIENT_SECRET `
                                --tenant $env:AZURE_TENANT_ID `
                                --output none

                            if ($LASTEXITCODE -ne 0) {
                                throw "Azure authentication failed"
                            }

                            Write-Host "Azure login successful"

                            az account set `
                                --subscription $env:AZURE_SUBSCRIPTION_ID

                            if ($LASTEXITCODE -ne 0) {
                                throw "Azure subscription selection failed"
                            }

                            Write-Host "Azure subscription selected"

                            $image = "docker.io/$($env:IMAGE_NAME):$($env:IMAGE_TAG)"

                            Write-Host "Deploying image: $image"

                            az webapp sitecontainers update `
                                --name $env:WEBAPP_NAME `
                                --resource-group $env:RESOURCE_GROUP `
                                --container-name $env:CONTAINER_NAME `
                                --image $image `
                                --output none

                            if ($LASTEXITCODE -ne 0) {
                                throw "Azure deployment failed"
                            }

                            Write-Host "Azure deployment command successful"

                            $hostname = az webapp show `
                                --name $env:WEBAPP_NAME `
                                --resource-group $env:RESOURCE_GROUP `
                                --query defaultHostName `
                                --output tsv

                            if ($LASTEXITCODE -ne 0 -or !$hostname) {
                                throw "Cannot retrieve Azure hostname"
                            }

                            Set-Content `
                                -Path azure-hostname.txt `
                                -Value $hostname `
                                -Encoding ASCII

                            Write-Host "Application URL: https://$hostname"
                        }
                        finally {
                            Remove-Item $env:AZURE_CONFIG_DIR `
                                -Recurse `
                                -Force `
                                -ErrorAction SilentlyContinue
                        }
                    '''
                }
            }
        }

        // ========================================
        // STAGE 8: DEPLOYMENT VERIFICATION
        // ========================================

        stage('8. Verification') {
            steps {
                echo 'Verifying Azure application health'

                powershell '''
                    $ErrorActionPreference = "Stop"

                    $hostname = (Get-Content azure-hostname.txt -Raw).Trim()

                    $url = "https://$hostname/health"

                    Write-Host "Waiting for Azure application to start..."

                    Start-Sleep -Seconds 30

                    for ($i = 1; $i -le 20; $i++) {

                        Write-Host "Health check attempt $i of 20"

                        try {
                            $response = Invoke-RestMethod `
                                -Uri $url `
                                -TimeoutSec 15 `
                                -ErrorAction Stop

                            if ($response.status -eq "ok") {

                                Write-Host "Application health check passed"
                                Write-Host "Website: https://$hostname"
                                Write-Host "Application is running successfully"

                                exit 0
                            }
                        }
                        catch {
                            Write-Host "Application is starting. Retrying..."
                        }

                        Start-Sleep -Seconds 10
                    }

                    throw "Application health verification failed"
                '''
            }
        }
    }

    // ========================================
    // POST-BUILD ACTIONS
    // ========================================

    post {
        always {
            echo 'Cleaning up temporary test container'

            bat '''
                @echo off
                docker rm -f %TEST_CONTAINER% >nul 2>&1
                exit /b 0
            '''
        }

        success {
            echo '========================================'
            echo 'CI/CD PIPELINE COMPLETED SUCCESSFULLY'
            echo '========================================'
            echo 'Source code checked out successfully'
            echo 'Dependencies installed successfully'
            echo 'Application build successful'
            echo 'All automated tests passed'
            echo 'Docker image built successfully'
            echo 'Docker image published successfully'
            echo "Docker image: ${IMAGE_NAME}:${IMAGE_TAG}"
            echo "Azure Web App: ${WEBAPP_NAME}"
            echo 'Azure application health check passed'
            echo '========================================'
        }

        failure {
            echo '========================================'
            echo 'CI/CD PIPELINE FAILED'
            echo 'Check Console Output for error details'
            echo '========================================'
        }
    }
}
