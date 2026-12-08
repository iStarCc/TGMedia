import { TrimApp } from "@trimjs/web-app";
import { AUTH_RESULT_MESSAGE } from "@/utils/fnos";

const result = new TrimApp().parseAppAuthCallback(window.location.href);
window.opener?.postMessage({ type: AUTH_RESULT_MESSAGE, result }, window.location.origin);
window.close();
