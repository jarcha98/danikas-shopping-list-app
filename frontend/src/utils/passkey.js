function bufferToBase64URL(buffer) {
  const bytes = new Uint8Array(buffer);
  let str = "";
  bytes.forEach((b) => {
    str += String.fromCharCode(b);
  });
  return btoa(str).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

function base64URLToBuffer(base64url) {
  const padding = "=".repeat((4 - (base64url.length % 4)) % 4);
  const base64 = (base64url + padding).replace(/-/g, "+").replace(/_/g, "/");
  const str = atob(base64);
  const buffer = new ArrayBuffer(str.length);
  const view = new Uint8Array(buffer);
  for (let i = 0; i < str.length; i += 1) {
    view[i] = str.charCodeAt(i);
  }
  return buffer;
}

function prepareCreationOptions(options) {
  return {
    ...options,
    challenge: base64URLToBuffer(options.challenge),
    user: {
      ...options.user,
      id: base64URLToBuffer(options.user.id),
    },
    excludeCredentials: (options.excludeCredentials || []).map((cred) => ({
      ...cred,
      id: base64URLToBuffer(cred.id),
    })),
  };
}

function prepareRequestOptions(options) {
  return {
    ...options,
    challenge: base64URLToBuffer(options.challenge),
    allowCredentials: (options.allowCredentials || []).map((cred) => ({
      ...cred,
      id: base64URLToBuffer(cred.id),
    })),
  };
}

export function passkeysAvailable() {
  return (
    typeof window !== "undefined" &&
    window.PublicKeyCredential &&
    typeof window.PublicKeyCredential.isUserVerifyingPlatformAuthenticatorAvailable ===
      "function"
  );
}

export async function platformAuthenticatorAvailable() {
  if (!passkeysAvailable()) return false;
  try {
    return await window.PublicKeyCredential.isUserVerifyingPlatformAuthenticatorAvailable();
  } catch {
    return false;
  }
}

export async function createPasskeyFromOptions(options) {
  const credential = await navigator.credentials.create({
    publicKey: prepareCreationOptions(options),
  });

  const attestation = credential;
  return {
    id: attestation.id,
    rawId: bufferToBase64URL(attestation.rawId),
    type: attestation.type,
    response: {
      clientDataJSON: bufferToBase64URL(attestation.response.clientDataJSON),
      attestationObject: bufferToBase64URL(attestation.response.attestationObject),
    },
  };
}

export async function getPasskeyAssertionFromOptions(options) {
  const assertion = await navigator.credentials.get({
    publicKey: prepareRequestOptions(options),
  });

  return {
    id: assertion.id,
    rawId: bufferToBase64URL(assertion.rawId),
    type: assertion.type,
    response: {
      clientDataJSON: bufferToBase64URL(assertion.response.clientDataJSON),
      authenticatorData: bufferToBase64URL(assertion.response.authenticatorData),
      signature: bufferToBase64URL(assertion.response.signature),
      userHandle: assertion.response.userHandle
        ? bufferToBase64URL(assertion.response.userHandle)
        : null,
    },
  };
}
