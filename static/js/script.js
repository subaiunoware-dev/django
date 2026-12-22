document.addEventListener('DOMContentLoaded', function () {
    // ------------------------------------------------------------------
    // 1. Mobile Sidebar Toggle
    // ------------------------------------------------------------------
    const sidebar = document.getElementById('appSidebar');
    const sidebarToggle = document.getElementById('sidebarToggle');
    const sidebarOverlay = document.getElementById('sidebarOverlay');

    function closeSidebar() {
        if (sidebar) sidebar.classList.remove('show');
        if (sidebarOverlay) sidebarOverlay.classList.remove('show');
    }

    if (sidebarToggle && sidebar) {
        sidebarToggle.addEventListener('click', function () {
            sidebar.classList.toggle('show');
            if (sidebarOverlay) sidebarOverlay.classList.toggle('show');
        });
    }

    if (sidebarOverlay) {
        sidebarOverlay.addEventListener('click', closeSidebar);
    }

    // ------------------------------------------------------------------
    // 2. Auto-dismiss Flash Alerts after 5 seconds
    // ------------------------------------------------------------------
    const autoAlerts = document.querySelectorAll('.alert.alert-dismissible');
    autoAlerts.forEach(function (alertEl) {
        setTimeout(function () {
            if (typeof bootstrap !== 'undefined' && bootstrap.Alert) {
                const bsAlert = bootstrap.Alert.getOrCreateInstance(alertEl);
                bsAlert.close();
            }
        }, 5000);
    });

    // ------------------------------------------------------------------
    // 3. Delete Confirmation Modal (submits CSRF-protected POST form)
    // ------------------------------------------------------------------
    const deleteModalEl = document.getElementById('confirmDeleteModal');
    const deleteMessageEl = document.getElementById('confirmDeleteMessage');
    const deleteFormEl = document.getElementById('confirmDeleteForm');

    if (deleteModalEl && deleteFormEl) {
        document.querySelectorAll('[data-delete-url]').forEach(function (btn) {
            btn.addEventListener('click', function () {
                const url = btn.getAttribute('data-delete-url');
                const message =
                    btn.getAttribute('data-delete-message') ||
                    'Are you sure you want to delete this record? This action cannot be undone.';

                deleteFormEl.setAttribute('action', url);
                if (deleteMessageEl) {
                    deleteMessageEl.textContent = message;
                }

                const modal = bootstrap.Modal.getOrCreateInstance(deleteModalEl);
                modal.show();
            });
        });
    }

    // ------------------------------------------------------------------
    // 4. Password Visibility Toggle
    // ------------------------------------------------------------------
    document.querySelectorAll('[data-toggle-password]').forEach(function (btn) {
        btn.addEventListener('click', function () {
            const targetId = btn.getAttribute('data-toggle-password');
            const input = document.getElementById(targetId);
            if (!input) return;

            const isPassword = input.getAttribute('type') === 'password';
            input.setAttribute('type', isPassword ? 'text' : 'password');

            const icon = btn.querySelector('i');
            if (icon) {
                icon.classList.toggle('bi-eye', !isPassword);
                icon.classList.toggle('bi-eye-slash', isPassword);
            }
        });
    });

    // ------------------------------------------------------------------
    // 5. Basic Client-Side Form Validation
    // ------------------------------------------------------------------
    function getErrorContainer(input) {
        if (input.parentElement && input.parentElement.classList.contains('input-group')) {
            return input.parentElement.parentElement;
        }
        return input.parentElement;
    }

    function showFieldError(input, message) {
        input.classList.add('is-invalid');
        const container = getErrorContainer(input);
        let feedback = container.querySelector('.js-invalid-feedback');
        if (!feedback) {
            feedback = document.createElement('div');
            feedback.className = 'invalid-feedback js-invalid-feedback d-block';
            container.appendChild(feedback);
        }
        feedback.textContent = message;
    }

    function clearFieldError(input) {
        input.classList.remove('is-invalid');
        const container = getErrorContainer(input);
        const feedback = container.querySelector('.js-invalid-feedback');
        if (feedback) {
            feedback.remove();
        }
    }

    document.querySelectorAll('form[data-validate="true"]').forEach(function (form) {
        form.addEventListener('submit', function (event) {
            let isValid = true;

            // Clear previous JS validation messages
            form.querySelectorAll('.js-invalid-feedback').forEach(function (el) {
                el.remove();
            });
            form.querySelectorAll('.is-invalid').forEach(function (el) {
                el.classList.remove('is-invalid');
            });

            // Required fields check
            form.querySelectorAll('[required]').forEach(function (field) {
                if (!field.value.trim()) {
                    showFieldError(field, 'This field is required.');
                    isValid = false;
                }
            });

            // Email format check
            const emailField = form.querySelector('input[type="email"]');
            if (emailField && emailField.value.trim()) {
                const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
                if (!emailRegex.test(emailField.value.trim())) {
                    showFieldError(emailField, 'Please enter a valid email address.');
                    isValid = false;
                }
            }

            // Phone number check
            const phoneField = form.querySelector('input[name="phone_number"]');
            if (phoneField && phoneField.value.trim()) {
                const digits = phoneField.value.replace(/\D/g, '');
                if (digits.length < 7 || digits.length > 15) {
                    showFieldError(phoneField, 'Phone number must contain 7 to 15 digits.');
                    isValid = false;
                }
            }

            // Password match & length check (Add / Edit Student)
            const passwordField =
                form.querySelector('input[name="password"]') ||
                form.querySelector('input[name="new_password"]');
            const confirmField = form.querySelector('input[name="confirm_password"]');

            if (passwordField && confirmField) {
                const pwd = passwordField.value;
                const confirmPwd = confirmField.value;
                if (form.dataset.formType === 'student' && (pwd || confirmPwd)) {
                    if (pwd.length < 8) {
                        showFieldError(passwordField, 'Password must be at least 8 characters long.');
                        isValid = false;
                    }
                    if (pwd !== confirmPwd) {
                        showFieldError(confirmField, 'Passwords do not match.');
                        isValid = false;
                    }
                }
            }

            // Task date check (Due Date >= Assigned Date)
            const assignedDateField = form.querySelector('input[name="assigned_date"]');
            const dueDateField = form.querySelector('input[name="due_date"]');
            if (
                assignedDateField &&
                dueDateField &&
                assignedDateField.value &&
                dueDateField.value
            ) {
                if (dueDateField.value < assignedDateField.value) {
                    showFieldError(
                        dueDateField,
                        'Due date cannot be earlier than the assigned date.'
                    );
                    isValid = false;
                }
            }

            if (!isValid) {
                event.preventDefault();
            }
        });

        // Remove error state while typing
        form.querySelectorAll('input, select, textarea').forEach(function (field) {
            field.addEventListener('input', function () {
                clearFieldError(field);
            });
            field.addEventListener('change', function () {
                clearFieldError(field);
            });
        });
    });
});
