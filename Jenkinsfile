// CI/CD pipeline for the Notes Keeper web app (Flask + MySQL)
// Plugins used: Git, GitHub, Pipeline, Docker Pipeline, JUnit,
//               Warnings Next Generation, Email Extension
pipeline {
    agent any

    triggers {
        githubPush()          // run on every push via the GitHub webhook
    }

    options {
        skipDefaultCheckout(true)
        timeout(time: 30, unit: 'MINUTES')
        buildDiscarder(logRotator(numToKeepStr: '10'))
    }

    environment {
        REPO_URL       = 'https://github.com/alisheikhy1158/notes-keeper-cicd.git'
        BRANCH         = 'main'
        APP_IMAGE      = "notes-keeper-app:${BUILD_NUMBER}"
        TEST_IMAGE     = "notes-keeper-selenium:${BUILD_NUMBER}"
        NETWORK        = 'notes-net'
        DB_CONTAINER   = 'notes-db'
        APP_CONTAINER  = 'notes-app'
        APP_PORT       = '5000'
        DB_NAME        = 'notesdb'
        DB_USER        = 'notes_user'
        DB_PASSWORD    = 'notes_pass'
        DB_ROOT_PASS   = 'root_pass'
        REPORT_DIR     = 'test-reports'
        EMAIL_TO       = 'muhammadali115893@gmail.com'
    }

    stages {

        stage('Stage 1: Code Linting') {
            steps {
                // Fetch the code from GitHub (Git plugin)
                git branch: "${BRANCH}", url: "${REPO_URL}"

                // Run flake8 inside a throwaway Python container (Docker Pipeline plugin)
                script {
                    docker.image('python:3.11-slim').inside {
                        withEnv(["HOME=${env.WORKSPACE}"]) {
                            sh '''
                                python -m venv .venv
                                . .venv/bin/activate
                                pip install --quiet --no-cache-dir flake8
                                flake8 app tests --output-file=flake8-report.txt --tee
                            '''
                        }
                    }
                }
            }
            post {
                always {
                    // Show lint warnings in the Jenkins UI and keep the raw report
                    recordIssues(tools: [flake8(pattern: 'flake8-report.txt')])
                    archiveArtifacts artifacts: 'flake8-report.txt', allowEmptyArchive: true
                }
            }
        }

        stage('Stage 2: Code Build') {
            steps {
                script {
                    docker.image('python:3.11-slim').inside {
                        withEnv(["HOME=${env.WORKSPACE}"]) {
                            sh '''
                                python -m venv .venv
                                . .venv/bin/activate
                                pip install --quiet --no-cache-dir -r requirements.txt
                                # Byte-compile every module; fails on any syntax error
                                python -m compileall -q app
                                # Import the app and list its routes to prove the build works
                                python -c "from app.app import app; print(app.url_map)"
                            '''
                        }
                    }
                }
            }
        }

        stage('Stage 3: Containerized Deployment') {
            steps {
                sh '''
                    # Build the application image
                    docker build -t $APP_IMAGE -t notes-keeper-app:latest .

                    # Shared network so the app can reach MySQL by container name
                    docker network inspect $NETWORK >/dev/null 2>&1 || docker network create $NETWORK

                    # Remove containers left from the previous run
                    docker rm -f $APP_CONTAINER $DB_CONTAINER >/dev/null 2>&1 || true

                    # Database server in its own container
                    docker run -d --name $DB_CONTAINER --network $NETWORK \
                        -e MYSQL_ROOT_PASSWORD=$DB_ROOT_PASS \
                        -e MYSQL_DATABASE=$DB_NAME \
                        -e MYSQL_USER=$DB_USER \
                        -e MYSQL_PASSWORD=$DB_PASSWORD \
                        -v notes-db-data:/var/lib/mysql \
                        --health-cmd="mysqladmin ping -h 127.0.0.1 -uroot -p$DB_ROOT_PASS" \
                        --health-interval=5s --health-timeout=5s --health-retries=30 \
                        mysql:8.0

                    echo "Waiting for MySQL to become healthy..."
                    for i in $(seq 1 40); do
                        STATUS=$(docker inspect -f '{{.State.Health.Status}}' $DB_CONTAINER)
                        [ "$STATUS" = "healthy" ] && break
                        sleep 5
                    done
                    [ "$STATUS" = "healthy" ] || { echo "MySQL did not start"; docker logs $DB_CONTAINER; exit 1; }

                    # Web application in a separate container
                    docker run -d --name $APP_CONTAINER --network $NETWORK \
                        -p $APP_PORT:5000 \
                        -e DB_HOST=$DB_CONTAINER \
                        -e DB_NAME=$DB_NAME \
                        -e DB_USER=$DB_USER \
                        -e DB_PASSWORD=$DB_PASSWORD \
                        --restart unless-stopped \
                        $APP_IMAGE

                    # /health runs "SELECT 1" on MySQL, so a 200 proves both
                    # that the port is reachable and that app -> DB works
                    echo "Verifying the app on port $APP_PORT..."
                    for i in $(seq 1 20); do
                        if curl -fs http://localhost:$APP_PORT/health; then
                            echo ""
                            echo "Application is up and connected to the database."
                            exit 0
                        fi
                        sleep 3
                    done
                    echo "Application health check failed"
                    docker logs $APP_CONTAINER
                    exit 1
                '''
            }
        }

        stage('Stage 4: Containerized Selenium Testing') {
            steps {
                sh '''
                    # Image with the test cases, Chromium, ChromeDriver, Selenium and pytest
                    docker build -t $TEST_IMAGE tests/selenium

                    rm -rf $REPORT_DIR && mkdir -p $REPORT_DIR

                    # Run tests on the same network as the app and write
                    # report.xml (JUnit format) into the workspace
                    docker run --rm --name notes-selenium-$BUILD_NUMBER \
                        --network $NETWORK --shm-size=1g \
                        --user $(id -u):$(id -g) \
                        -e APP_URL=http://$APP_CONTAINER:5000 \
                        -v "$WORKSPACE/$REPORT_DIR:/reports" \
                        $TEST_IMAGE
                '''
            }
            post {
                always {
                    junit allowEmptyResults: true, testResults: 'test-reports/report.xml'
                    archiveArtifacts artifacts: 'test-reports/*.xml', allowEmptyArchive: true, fingerprint: true
                }
            }
        }
    }

    // Stage 5: Email Notification
    // Kept in post { always } so the mail goes out on success AND on failure.
    post {
        always {
            emailext(
                to: "${EMAIL_TO}",
                subject: "Jenkins Build #${BUILD_NUMBER} - ${currentBuild.currentResult}: ${JOB_NAME}",
                mimeType: 'text/html',
                body: """
                    <h3>Notes Keeper CI/CD Pipeline</h3>
                    <p><b>Job:</b> ${env.JOB_NAME}</p>
                    <p><b>Build Number:</b> ${env.BUILD_NUMBER}</p>
                    <p><b>Status:</b> ${currentBuild.currentResult}</p>
                    <p><b>Build URL:</b> <a href="${env.BUILD_URL}">${env.BUILD_URL}</a></p>
                    <p><b>Duration:</b> ${currentBuild.durationString}</p>
                    <p>The Selenium test report (report.xml) is attached.</p>
                """,
                attachmentsPattern: 'test-reports/report.xml'
            )
        }
    }
}
