import '@testing-library/jest-dom/vitest';
import { cleanup } from '@testing-library/react';
import { afterEach, vi } from 'vitest';

Object.defineProperty(window, 'matchMedia', {
  writable: true,
  value: (media: string) => ({ media, matches: false, addEventListener: vi.fn(), removeEventListener: vi.fn() }),
});
window.scrollTo = vi.fn();
HTMLDialogElement.prototype.close = function () { this.open = false; };
HTMLDialogElement.prototype.showModal = function () { this.open = true; };

afterEach(() => { cleanup(); vi.restoreAllMocks(); });
