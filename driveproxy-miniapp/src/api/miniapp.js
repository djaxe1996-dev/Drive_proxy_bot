const API_BASE =
  import.meta.env.VITE_API_BASE_URL ||
  (
    import.meta.env.DEV
      ? "http://127.0.0.1:8080"
      : ""
  );

const normalizedApiBase =
  API_BASE.replace(/\/$/, "");


function getTelegramInitData() {
  const tg = window.Telegram?.WebApp;

  if (!tg) {
    throw new Error(
      "Telegram WebApp API недоступен",
    );
  }

  tg.ready();
  tg.expand();

  const initData = tg.initData;

  if (!initData) {
    throw new Error(
      "Нет Telegram initData. Откройте Mini App через Telegram.",
    );
  }

  return initData;
}


async function miniAppRequest(
  path,
  body = {},
) {
  if (!normalizedApiBase) {
    throw new Error(
      "Не задан адрес DriveProxy API. Укажите VITE_API_BASE_URL перед сборкой.",
    );
  }

  const initData =
    getTelegramInitData();

  let response;

  try {
    response = await fetch(
      `${normalizedApiBase}${path}`,
      {
        method: "POST",

        headers: {
          "Content-Type":
            "application/json",
        },

        body: JSON.stringify({
          init_data: initData,
          ...body,
        }),
      },
    );
  } catch (error) {
    console.error(
      "DriveProxy API connection error:",
      error,
    );

    throw new Error(
      "Не удалось подключиться к DriveProxy API",
    );
  }

  let data;

  try {
    data =
      await response.json();
  } catch {
    throw new Error(
      "Backend вернул некорректный ответ",
    );
  }

  if (!response.ok) {
    throw new Error(
      data?.detail ||
        `Ошибка API: ${response.status}`,
    );
  }

  return data;
}


// =========================================================
// PROFILE
// =========================================================

export async function getMiniAppProfile() {
  return miniAppRequest(
    "/api/miniapp/profile",
  );
}


// =========================================================
// DEVICES
// =========================================================

export async function getMiniAppDevices() {
  return miniAppRequest(
    "/api/miniapp/devices",
  );
}

export async function deleteMiniAppDevice(
  hwid,
) {
  if (!hwid) {
    throw new Error(
      "HWID устройства отсутствует",
    );
  }

  return miniAppRequest(
    "/api/miniapp/devices/delete",
    {
      hwid,
    },
  );
}

export async function renewMiniAppSubscription() {
  return miniAppRequest(
    "/api/miniapp/renew",
  );
}
