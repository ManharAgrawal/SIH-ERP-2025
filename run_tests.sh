#!/bin/bash

# Test Runner Script for ERP System
# This script provides easy commands to run tests

echo "=================================="
echo "  ERP System - Test Runner"
echo "=================================="
echo ""

# Function to display menu
show_menu() {
    echo "Select an option:"
    echo "1. Run all tests"
    echo "2. Run all tests with verbose output"
    echo "3. Run tests with coverage report"
    echo "4. Run specific test class"
    echo "5. Run registration tests only"
    echo "6. Run login tests only"
    echo "7. Run integration tests only"
    echo "8. Run and stop on first failure"
    echo "9. Run only failed tests"
    echo "0. Exit"
    echo ""
}

# Main loop
while true; do
    show_menu
    read -p "Enter your choice [0-9]: " choice
    echo ""
    
    case $choice in
        1)
            echo "Running all tests..."
            pytest
            ;;
        2)
            echo "Running all tests with verbose output..."
            pytest -v
            ;;
        3)
            echo "Running tests with coverage report..."
            pytest --cov=users --cov-report=html --cov-report=term
            echo ""
            echo "Coverage report generated in htmlcov/index.html"
            ;;
        4)
            echo "Available test classes:"
            echo "  - TestRegisterView"
            echo "  - TestLoginView"
            echo "  - TestVerifyOTPView"
            echo "  - TestForgetPasswordView"
            echo "  - TestResetPasswordView"
            echo "  - TestRefreshTokenView"
            echo "  - TestLogoutView"
            echo "  - TestUpdateUserView"
            echo "  - TestDeleteUserView"
            echo "  - TestGetAllUsersView"
            echo "  - TestIntegrationFlows"
            echo ""
            read -p "Enter test class name: " classname
            pytest users/testcases/test.py::$classname -v
            ;;
        5)
            echo "Running registration tests..."
            pytest users/testcases/test.py::TestRegisterView -v
            ;;
        6)
            echo "Running login tests..."
            pytest users/testcases/test.py::TestLoginView -v
            ;;
        7)
            echo "Running integration tests..."
            pytest users/testcases/test.py::TestIntegrationFlows -v
            ;;
        8)
            echo "Running tests (stop on first failure)..."
            pytest -x -v
            ;;
        9)
            echo "Running only failed tests..."
            pytest --lf -v
            ;;
        0)
            echo "Exiting..."
            exit 0
            ;;
        *)
            echo "Invalid option. Please try again."
            ;;
    esac
    
    echo ""
    echo "=================================="
    echo ""
done
