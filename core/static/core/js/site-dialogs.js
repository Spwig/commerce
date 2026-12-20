/* Copyright (c) 2025-2026 Spwig contributors. Licensed under AGPL-3.0. */

/**
 * Dialogs for pages outside the admin: the storefront, customer account pages
 * and the portals.
 *
 * Their scripts call AdminModal.alert / confirm / prompt / toast, but
 * admin-modal.js and the styles it needs load only in the admin, so those calls
 * threw. This gives them the same API on the browser's own dialogs. A page that
 * loads the real AdminModal keeps it: this script then does nothing.
 *
 * CSP-safe: no inline code or styles, and no markup is built from the messages.
 */
(function () {
  'use strict';

  // admin-modal.js declares `const AdminModal`, which is not a window property.
  if (typeof AdminModal !== 'undefined' || typeof window.AdminModal !== 'undefined') {
    return;
  }

  function messageOf(options) {
    if (options && typeof options === 'object') {
      return String(options.message || '');
    }
    return options == null ? '' : String(options);
  }

  window.AdminModal = {
    alert: function (options) {
      window.alert(messageOf(options));
      return Promise.resolve();
    },
    confirm: function (options) {
      return Promise.resolve(window.confirm(messageOf(options)));
    },
    prompt: function (options) {
      const defaultValue = options && typeof options === 'object' ? options.defaultValue || '' : '';
      return Promise.resolve(window.prompt(messageOf(options), defaultValue));
    },
    toast: function (message, type) {
      // The storefront has its own toast (frontend-utils.js); elsewhere, a dialog.
      if (typeof window.showNotification === 'function') {
        window.showNotification(messageOf(message), type || 'info');
      } else {
        window.alert(messageOf(message));
      }
    },
  };
})();
