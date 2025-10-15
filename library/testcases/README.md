# Library Module Test Cases

## Overview
Comprehensive test suite for the library management system using pytest.

## Test Structure

```
library/testcases/
├── __init__.py
├── conftest.py          # Pytest fixtures and configuration
├── test_models.py       # Model tests
├── test_views.py        # API endpoint tests
├── test_utils.py        # Utility function tests
└── README.md           # This file
```

## Running Tests

### Install pytest and dependencies
```bash
pip install pytest pytest-django pytest-cov
```

### Run all library tests
```bash
pytest library/testcases/
```

### Run specific test file
```bash
pytest library/testcases/test_models.py
pytest library/testcases/test_views.py
pytest library/testcases/test_utils.py
```

### Run specific test class
```bash
pytest library/testcases/test_models.py::TestBookModel
pytest library/testcases/test_views.py::TestBookViewSet
```

### Run specific test
```bash
pytest library/testcases/test_models.py::TestBookModel::test_book_creation
```

### Run with coverage
```bash
pytest library/testcases/ --cov=library --cov-report=html
```

### Run with verbose output
```bash
pytest library/testcases/ -v
```

### Run with print statements
```bash
pytest library/testcases/ -s
```

## Test Coverage

### Models (test_models.py)
- ✅ Book model creation and methods
- ✅ LibraryCard model creation and methods
- ✅ BookIssue model creation and methods
- ✅ FinePayment model creation and methods
- ✅ Book availability tracking
- ✅ Fine calculation
- ✅ Overdue detection
- ✅ Book return process

### Views/API Endpoints (test_views.py)
- ✅ Book CRUD operations
- ✅ Book search and filtering
- ✅ Library card management
- ✅ Book issue/return operations
- ✅ Fine payment recording
- ✅ Library statistics
- ✅ Permission checks
- ✅ Student vs Staff access control

### Utilities (test_utils.py)
- ✅ Library card number generation
- ✅ Email notifications
- ✅ Batch operations (reminders, fines)
- ✅ Card expiry handling

## Test Fixtures

Available fixtures (defined in conftest.py):
- `staff_user` - Staff user account
- `student_user` - Student user account
- `student_profile` - Student profile
- `book` - Test book
- `library_card` - Test library card
- `book_issue` - Test book issue
- `api_client` - API client
- `authenticated_staff_client` - Authenticated staff client
- `authenticated_student_client` - Authenticated student client

## Example Usage

```python
@pytest.mark.django_db
def test_my_feature(book, library_card):
    # Use fixtures in your test
    assert book.is_available()
    assert library_card.can_issue_book()
```

## Test Scenarios Covered

### Book Management
1. Create, read, update, delete books
2. Search books by various criteria
3. Check book availability
4. Update book status

### Library Card Management
1. Create library cards
2. Validate card status
3. Check book issue limits
4. Suspend/activate cards
5. Track fines

### Book Issue/Return
1. Issue books to students
2. Return books
3. Calculate fines for overdue books
4. Send reminders
5. Handle overdue scenarios

### Fine Management
1. Calculate fines automatically
2. Record fine payments
3. Track pending fines
4. Update card status based on fines

### Permissions
1. Staff can manage all resources
2. Students can only view their own data
3. Unauthenticated users are denied access

## Continuous Integration

Add to your CI/CD pipeline:

```yaml
# .github/workflows/tests.yml
- name: Run Library Tests
  run: |
    pytest library/testcases/ --cov=library --cov-report=xml
```

## Writing New Tests

### Template for new test
```python
import pytest

@pytest.mark.django_db
class TestMyFeature:
    """Test my new feature"""
    
    def test_something(self, authenticated_staff_client):
        """Test something specific"""
        url = '/api/library/endpoint/'
        response = authenticated_staff_client.get(url)
        
        assert response.status_code == 200
        assert 'expected_key' in response.data
```

## Best Practices

1. **Use fixtures** - Reuse common test data
2. **Test one thing** - Each test should test one specific behavior
3. **Clear names** - Test names should describe what they test
4. **Arrange-Act-Assert** - Structure tests clearly
5. **Clean up** - Use pytest-django's database rollback
6. **Mock external services** - Don't send real emails in tests

## Troubleshooting

### Tests fail with database errors
```bash
# Create test database
python manage.py migrate --run-syncdb
```

### Import errors
```bash
# Ensure PYTHONPATH includes project root
export PYTHONPATH="${PYTHONPATH}:/path/to/SIH_ERP"
```

### Slow tests
```bash
# Run in parallel
pytest library/testcases/ -n auto
```

## Test Statistics

- **Total Tests:** 40+
- **Model Tests:** 15+
- **View Tests:** 20+
- **Utility Tests:** 5+
- **Coverage Target:** >90%

## Next Steps

1. Add integration tests
2. Add performance tests
3. Add load tests
4. Add security tests
5. Increase coverage to 100%
