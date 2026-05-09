/**
 * PaperAI — Frontend Interactivity
 * Handles sidebar toggle, drag-and-drop upload, and collapsible sections.
 */

document.addEventListener('DOMContentLoaded', function () {

    // ---- Sidebar Toggle (mobile) ----
    const menuToggle = document.getElementById('menu-toggle');
    const sidebar = document.getElementById('sidebar');

    if (menuToggle && sidebar) {
        menuToggle.addEventListener('click', function () {
            sidebar.classList.toggle('open');
        });

        // Close sidebar when clicking outside on mobile
        document.addEventListener('click', function (e) {
            if (
                window.innerWidth <= 768 &&
                sidebar.classList.contains('open') &&
                !sidebar.contains(e.target) &&
                !menuToggle.contains(e.target)
            ) {
                sidebar.classList.remove('open');
            }
        });
    }

    // ---- Drag & Drop Upload ----
    const dropZone = document.getElementById('drop-zone');
    const fileInput = document.getElementById('id_file');
    const fileNameDisplay = document.getElementById('file-name');

    if (dropZone && fileInput) {
        // Drag events
        ['dragenter', 'dragover'].forEach(event => {
            dropZone.addEventListener(event, function (e) {
                e.preventDefault();
                dropZone.classList.add('drag-over');
            });
        });

        ['dragleave', 'drop'].forEach(event => {
            dropZone.addEventListener(event, function (e) {
                e.preventDefault();
                dropZone.classList.remove('drag-over');
            });
        });

        // Drop handler
        dropZone.addEventListener('drop', function (e) {
            const files = e.dataTransfer.files;
            if (files.length > 0) {
                fileInput.files = files;
                showFileName(files[0].name);
            }
        });

        // File input change
        fileInput.addEventListener('change', function () {
            if (fileInput.files.length > 0) {
                showFileName(fileInput.files[0].name);
            }
        });

        function showFileName(name) {
            if (fileNameDisplay) {
                fileNameDisplay.textContent = '📄 ' + name;
            }
        }
    }

    // ---- Collapsible Sections ----
    window.toggleCollapse = function (id) {
        const content = document.getElementById(id);
        const card = document.getElementById(id + '-card');

        if (content) {
            content.classList.toggle('expanded');
        }

        if (card) {
            const icon = card.querySelector('.collapse-icon');
            if (icon) {
                icon.classList.toggle('rotated');
            }
        }
    };

    // ---- Auto-dismiss alerts after 5 seconds ----
    const alerts = document.querySelectorAll('.alert');
    alerts.forEach(function (alert) {
        setTimeout(function () {
            alert.style.opacity = '0';
            alert.style.transform = 'translateY(-10px)';
            setTimeout(function () {
                alert.remove();
            }, 300);
        }, 5000);
    });

});
