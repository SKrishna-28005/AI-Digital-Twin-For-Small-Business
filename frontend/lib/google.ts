export interface GoogleAccountsId {
  initialize: (cfg: {
    client_id: string;
    callback: (resp: { credential?: string }) => void;
  }) => void;
  renderButton: (el: HTMLElement, opts: Record<string, unknown>) => void;
  disableAutoSelect?: () => void;
}

export interface GoogleTokenResponse {
  access_token?: string;
  error?: string;
}

export interface GoogleTokenClient {
  requestAccessToken: (overrideConfig?: { prompt?: string }) => void;
}

export interface GoogleOAuth2 {
  initTokenClient: (cfg: {
    client_id: string;
    scope: string;
    callback: (resp: GoogleTokenResponse) => void;
  }) => GoogleTokenClient;
}

export interface GoogleNamespace {
  accounts?: { id?: GoogleAccountsId; oauth2?: GoogleOAuth2 };
}

declare global {
  interface Window {
    google?: GoogleNamespace;
  }
}

export function googleAccountsId(): GoogleAccountsId | undefined {
  return window.google?.accounts?.id;
}

export function googleOAuth2(): GoogleOAuth2 | undefined {
  return window.google?.accounts?.oauth2;
}

/** Tells GSI to forget the current account so it won't auto-sign the user back in. */
export function disableGoogleAutoSelect(): void {
  window.google?.accounts?.id?.disableAutoSelect?.();
}