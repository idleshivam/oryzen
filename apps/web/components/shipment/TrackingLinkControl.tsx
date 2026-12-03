"use client";

import { useState } from "react";
import { createTrackingLink, revokeTrackingLink } from "@/lib/api";

export function TrackingLinkControl({
  shipmentId,
}: {
  shipmentId: number;
}) {
  const [isOpen, setIsOpen] = useState(false);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [expiresInDays, setExpiresInDays] = useState(30);
  const [trackingUrl, setTrackingUrl] = useState<string | null>(null);
  const [accessToken, setAccessToken] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [isBusy, setIsBusy] = useState(false);

  async function handleCreate(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setNotice(null);
    setIsBusy(true);
    try {
      const link = await createTrackingLink(
        shipmentId,
        email,
        password,
        expiresInDays,
      );
      setTrackingUrl(new URL(link.tracking_path, window.location.origin).href);
      setAccessToken(link.access_token);
      setNotice(`Link expires ${new Date(link.expires_at).toLocaleString()}.`);
    } catch (requestError) {
      setError(
        requestError instanceof Error
          ? requestError.message
          : "Unable to create the tracking link.",
      );
    } finally {
      setPassword("");
      setIsBusy(false);
    }
  }

  async function handleRevoke() {
    if (!accessToken) return;
    setError(null);
    setNotice(null);
    setIsBusy(true);
    try {
      await revokeTrackingLink(shipmentId, accessToken);
      setTrackingUrl(null);
      setAccessToken(null);
      setNotice("The active tracking link has been revoked.");
    } catch (requestError) {
      setError(
        requestError instanceof Error
          ? requestError.message
          : "Unable to revoke the tracking link.",
      );
    } finally {
      setIsBusy(false);
    }
  }

  async function handleCopyLink() {
    if (!trackingUrl) return;
    try {
      await navigator.clipboard.writeText(trackingUrl);
      setNotice("Tracking link copied.");
    } catch {
      setError("Clipboard access is unavailable. Copy the link directly.");
    }
  }

  return (
    <div className="relative">
      <button
        type="button"
        className="inline-flex items-center gap-1.5 rounded-lg border border-gray-200 bg-white px-3 py-1.5 text-xs font-semibold text-gray-600 transition-colors hover:bg-gray-50"
        aria-expanded={isOpen}
        onClick={() => setIsOpen((open) => !open)}
      >
        Share Tracking
      </button>
      {isOpen && (
        <section
          aria-label="Client tracking link"
          className="absolute right-0 top-full z-40 mt-2 w-[min(22rem,calc(100vw-2rem))] rounded-xl border border-gray-200 bg-white p-4 text-left shadow-xl"
        >
          <div className="flex items-start justify-between gap-3">
            <div>
              <h2 className="text-sm font-bold text-gray-900">
                Client tracking link
              </h2>
              <p className="mt-1 text-xs text-gray-500">
                Sign in with a staff account that has shipment update access.
                Credentials are not saved.
              </p>
            </div>
            <button
              type="button"
              aria-label="Close tracking link panel"
              className="text-lg leading-none text-gray-400 hover:text-gray-700"
              onClick={() => setIsOpen(false)}
            >
              ×
            </button>
          </div>

          {!trackingUrl && (
            <form className="mt-4 space-y-3" onSubmit={handleCreate}>
              <label className="block text-xs font-medium text-gray-700">
                Staff email
                <input
                  autoComplete="username"
                  className="mt-1 w-full rounded-lg border border-gray-300 px-3 py-2 text-sm"
                  type="email"
                  required
                  value={email}
                  onChange={(event) => setEmail(event.target.value)}
                />
              </label>
              <label className="block text-xs font-medium text-gray-700">
                Password
                <input
                  autoComplete="current-password"
                  className="mt-1 w-full rounded-lg border border-gray-300 px-3 py-2 text-sm"
                  type="password"
                  required
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                />
              </label>
              <label className="block text-xs font-medium text-gray-700">
                Link expires in (days)
                <input
                  className="mt-1 w-full rounded-lg border border-gray-300 px-3 py-2 text-sm"
                  type="number"
                  min={1}
                  max={365}
                  required
                  value={expiresInDays}
                  onChange={(event) =>
                    setExpiresInDays(Number(event.target.value))
                  }
                />
              </label>
              <button
                type="submit"
                disabled={isBusy}
                className="w-full rounded-lg bg-gray-900 px-3 py-2 text-sm font-semibold text-white hover:bg-gray-700 disabled:opacity-50"
              >
                {isBusy ? "Creating link..." : "Create secure link"}
              </button>
            </form>
          )}

          {trackingUrl && (
            <div className="mt-4 space-y-3">
              <label className="block text-xs font-medium text-gray-700">
                Shareable URL
                <input
                  className="mt-1 w-full rounded-lg border border-gray-300 bg-gray-50 px-3 py-2 text-xs"
                  readOnly
                  value={trackingUrl}
                />
              </label>
              <div className="flex gap-2">
                <button
                  type="button"
                  disabled={isBusy}
                  onClick={handleCopyLink}
                  className="flex-1 rounded-lg bg-gray-900 px-3 py-2 text-xs font-semibold text-white hover:bg-gray-700 disabled:opacity-50"
                >
                  Copy link
                </button>
                <button
                  type="button"
                  disabled={isBusy}
                  onClick={handleRevoke}
                  className="flex-1 rounded-lg border border-red-200 px-3 py-2 text-xs font-semibold text-red-700 hover:bg-red-50 disabled:opacity-50"
                >
                  {isBusy ? "Working..." : "Revoke link"}
                </button>
              </div>
            </div>
          )}

          {error && (
            <p className="mt-3 text-xs text-red-700" role="alert">
              {error}
            </p>
          )}
          {notice && (
            <p className="mt-3 text-xs text-green-700" aria-live="polite">
              {notice}
            </p>
          )}
        </section>
      )}
    </div>
  );
}
