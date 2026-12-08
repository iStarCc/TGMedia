import { TrimApp } from "@trimjs/web-app";

const APP_NAME = "tgmedia";
const SIDEBAR_GROUP = ["myFiles", "otherShare", "external", "favorites"];
export const AUTH_RESULT_MESSAGE = "tgmedia:auth-result";

let sdk: TrimApp | null = null;

function getSdk(): TrimApp {
  sdk ??= new TrimApp();
  return sdk;
}

/**
 * 向管理员申请目录授权。
 * 宿主内直接弹出选择器并在完成后返回 true；独立浏览器页通过授权路由打开新窗口，
 * 授权结果由回调页以 message 事件通知（见 onAuthResult），此时返回 false。
 */
export async function pickSharedFolder(): Promise<boolean> {
  const app = getSdk();
  await app.ready();

  if (app.isStandaloneWeb) {
    await app.openAppAuth(
      "pickSharedFile",
      {
        appName: APP_NAME,
        sidebarGroup: SIDEBAR_GROUP,
        redirectUri: `${import.meta.env.BASE_URL}callback.html`,
      },
      { target: "_blank", features: "width=750,height=630" },
    );
    return false;
  }

  const res = await app.pickSharedFile({
    title: "选择授权目录",
    okText: "确认授权",
    sidebarGroup: SIDEBAR_GROUP,
  });
  if (res && res.code !== 0) throw new Error(res.msg || "目录授权失败");
  return true;
}

export function onAuthResult(handler: () => void): () => void {
  const listener = (event: MessageEvent) => {
    if (event.origin === window.location.origin && event.data?.type === AUTH_RESULT_MESSAGE) {
      handler();
    }
  };
  window.addEventListener("message", listener);
  return () => window.removeEventListener("message", listener);
}
