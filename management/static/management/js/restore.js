/* Copyright (c) 2025-2026 Spwig contributors. Licensed under AGPL-3.0. */
(function () {
  'use strict';

  function readConfig() {
    const el = document.getElementById('restore-config');
    return el ? el.dataset : {};
  }

  document.addEventListener('DOMContentLoaded', function () {
    const config = readConfig();

    // restore_confirm.html: confirmation input gate
    const confirmInput = document.getElementById('confirm-input');
    const restoreBtn = document.getElementById('restore-btn');
    const restoreForm = document.getElementById('restore-form');

    if (confirmInput && restoreBtn) {
      confirmInput.addEventListener('input', function () {
        restoreBtn.disabled = this.value.toUpperCase() !== 'RESTORE';
      });
    }

    if (restoreForm) {
      restoreForm.addEventListener('submit', async function (e) {
        e.preventDefault();
        if (confirmInput && confirmInput.value.toUpperCase() !== 'RESTORE') {
          return false;
        }
        const confirmMsg =
          config.msgConfirmRestore ||
          'Are you absolutely sure you want to restore from this backup? This action cannot be undone.';
        if (
          !(await AdminModal.confirm({ message: confirmMsg, danger: true, confirmText: 'Restore' }))
        ) {
          return false;
        }
        if (restoreBtn) {
          restoreBtn.disabled = true;
          restoreBtn.innerHTML =
            '<i class="fas fa-spinner fa-spin"></i> ' +
            (config.msgStartingRestore || 'Starting Restore...');
        }
        restoreForm.submit();
      });
    }
  });
})();
