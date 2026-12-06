// Declarative Jenkins pipeline.
// Needs: a Jenkins agent with python3 + Google Chrome (see jenkins/Dockerfile),
// the HTML Publisher plugin, and a "Username with password" credential with
// ID 'browserstack-creds' (username = BrowserStack username, password = access key).

pipeline {
    agent any

    parameters {
        booleanParam(name: 'RUN_BROWSERSTACK', defaultValue: true,
                     description: 'Run the cross-browser stage on BrowserStack')
    }

    options {
        timeout(time: 45, unit: 'MINUTES')
        buildDiscarder(logRotator(numToKeepStr: '20'))
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
            }
        }

        stage('Setup venv') {
            steps {
                sh '''
                    python3 -m venv .venv
                    .venv/bin/pip install --upgrade pip
                    .venv/bin/pip install -r requirements.txt
                '''
            }
        }

        stage('Smoke tests (local headless)') {
            steps {
                sh '.venv/bin/python -m pytest -m smoke --headless --html=reports/smoke-report.html'
            }
        }

        stage('Cross-browser on BrowserStack') {
            when { expression { params.RUN_BROWSERSTACK } }
            steps {
                // Jenkins injects the credential as environment variables for this
                // block only, and masks the values in the console log.
                withCredentials([usernamePassword(credentialsId: 'browserstack-creds',
                                                  usernameVariable: 'BROWSERSTACK_USERNAME',
                                                  passwordVariable: 'BROWSERSTACK_ACCESS_KEY')]) {
                    sh '.venv/bin/python -m pytest --run-on browserstack -n 5 --html=reports/browserstack-report.html'
                }
            }
        }
    }

    post {
        // "always" runs even when a stage fails, so reports for failed runs get published too.
        always {
            publishHTML(target: [
                reportDir            : 'reports',
                reportFiles          : 'smoke-report.html, browserstack-report.html',
                reportName           : 'Test Reports',
                allowMissing         : true,
                alwaysLinkToLastBuild: true,
                keepAll              : true
            ])
            archiveArtifacts artifacts: 'reports/**', allowEmptyArchive: true
        }
    }
}
