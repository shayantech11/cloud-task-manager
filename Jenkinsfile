// Save as Jenkinsfile on jenkins-deploy. Run the agent as the Windows
// user who signed in to Docker Desktop. Only build trusted commits.
pipeline {
    agent { label 'cloud-windows-agent' }
    options {
        skipDefaultCheckout(true)
        disableConcurrentBuilds()
        timeout(time: 30, unit: 'MINUTES')
        buildDiscarder(logRotator(numToKeepStr: '10'))
    }
    triggers { pollSCM('H/2 * * * *') }
    environment {
        IMAGE_NAME = 'shayan8351/cloud-task-manager'
        IMAGE_TAG = "jenkins-${BUILD_NUMBER}"
        TEST_CONTAINER = "task-manager-test-${BUILD_NUMBER}"
        WEBAPP_NAME = 'shayan-task-manager'
        RESOURCE_GROUP = 'rg-task-manager'
        CONTAINER_NAME = 'main'
    }
    stages {
        stage('1. Checkout') {
            steps {
                deleteDir()
                checkout scm
                bat '''
                    @echo off
                    git log -1 --oneline || exit /b 1
                    whoami
                    docker version || exit /b 1
                    call az version
                    if errorlevel 1 exit /b 1
                '''
            }
        }

        stage('2. Dependency Installation') {
            steps {
                bat '''
                    @echo off
                    docker run -d --name "%TEST_CONTAINER%" -w /app python:3.13-slim sleep infinity || exit /b 1
                    docker cp . "%TEST_CONTAINER%:/app" || exit /b 1
                    docker exec "%TEST_CONTAINER%" python -m pip install --disable-pip-version-check --root-user-action=ignore -r requirements.txt || exit /b 1
                '''
            }
        }

        stage('3. Build') {
            steps {
                bat '''
                    @echo off
                    docker exec "%TEST_CONTAINER%" python -c "from app import create_app; create_app({'SQLALCHEMY_DATABASE_URI': 'sqlite:///:memory:'}); print('Build successful')"
                '''
            }
        }

        stage('4. Automated Tests') {
            steps {
                bat 'docker exec "%TEST_CONTAINER%" python -m pytest -v'
            }
        }

        stage('5. Docker Build') {
            steps {
                bat 'docker build -t "%IMAGE_NAME%:%IMAGE_TAG%" .'
            }
        }

        stage('6. Image Publishing') {
            steps {
                // Docker Desktop looks up the credential for this Windows account.
                // Do not replace it or sign out the agent after the push.
                bat '''
                    @echo off
                    whoami
                    docker context show || exit /b 1
                    if defined DOCKER_CONFIG echo A custom DOCKER_CONFIG is set for this agent.
                    docker push "%IMAGE_NAME%:%IMAGE_TAG%"
                    if errorlevel 1 exit /b 1
                '''
            }
        }

        stage('7. Deploy to Azure') {
            steps {
                withCredentials([
                    usernamePassword(credentialsId: 'azure-jenkins',
                        usernameVariable: 'AZURE_CLIENT_ID',
                        passwordVariable: 'AZURE_CLIENT_SECRET'),
                    string(credentialsId: 'azure-tenant-id', variable: 'AZURE_TENANT_ID'),
                    string(credentialsId: 'azure-subscription-id', variable: 'AZURE_SUBSCRIPTION_ID')
                ]) {
                    powershell '''
                        $ErrorActionPreference = "Stop"
                        $env:AZURE_CONFIG_DIR = Join-Path $env:TEMP ([guid]::NewGuid().ToString())
                        try {
                            az login --service-principal --username $env:AZURE_CLIENT_ID --password $env:AZURE_CLIENT_SECRET --tenant $env:AZURE_TENANT_ID --output none
                            if ($LASTEXITCODE -ne 0) { throw "Azure login failed" }

                            az account set --subscription $env:AZURE_SUBSCRIPTION_ID
                            if ($LASTEXITCODE -ne 0) { throw "Subscription selection failed" }

                            $site = @("--name", $env:WEBAPP_NAME, "--resource-group", $env:RESOURCE_GROUP)
                            $hostname = az webapp show @site --query defaultHostName --output tsv
                            if ($LASTEXITCODE -ne 0 -or !$hostname) { throw "Cannot read web app hostname" }

                            $image = "docker.io/$($env:IMAGE_NAME):$($env:IMAGE_TAG)"
                            Write-Host "Deploying $image"
                            az webapp sitecontainers update @site --container-name $env:CONTAINER_NAME --image $image --output none
                            if ($LASTEXITCODE -ne 0) { throw "Azure container update failed" }

                            Set-Content -Path azure-hostname.txt -Value $hostname -Encoding ASCII
                        } finally {
                            Remove-Item -LiteralPath $env:AZURE_CONFIG_DIR -Recurse -Force -ErrorAction SilentlyContinue
                        }
                    '''
                }
            }
        }

        stage('8. Verification') {
            steps {
                powershell '''
                    $ErrorActionPreference = "Stop"
                    $hostname = (Get-Content azure-hostname.txt -Raw).Trim()
                    $url = "https://$hostname/health"
                    Start-Sleep -Seconds 30
                    for ($i = 1; $i -le 20; $i++) {
                        try {
                            $response = Invoke-RestMethod -Uri $url -TimeoutSec 15
                            if ($response.status -eq "ok") {
                                Write-Host "Health check passed at $url"
                                exit 0
                            }
                        } catch {
                            Write-Host "Health check $i failed: $($_.Exception.Message)"
                        }
                        Start-Sleep -Seconds 10
                    }
                    throw "Health check failed at $url"
                '''
            }
        }
    }
    post {
        always {
            bat '''
                @echo off
                docker rm -f "%TEST_CONTAINER%" >nul 2>&1
                exit /b 0
            '''
        }
        success { echo "Published ${IMAGE_NAME}:${IMAGE_TAG}. Azure update accepted and health check passed." }
        failure { echo 'Check the first failed stage in Console Output.' }
    }
}
