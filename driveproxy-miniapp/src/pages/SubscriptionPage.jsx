import {
  useEffect,
  useState,
} from "react";

import { motion } from "framer-motion";

import {
  Bell,
  CalendarDays,
  ChevronRight,
  Copy,
  Crown,
  ExternalLink,
  Link as LinkIcon,
  MonitorSmartphone,
  RefreshCw,
  ShieldCheck,
  TriangleAlert,
} from "lucide-react";

import {
  deleteMiniAppDevice,
  getMiniAppDevices,
  getMiniAppProfile,
  renewMiniAppSubscription,
} from "../api/miniapp";

import Card from "../components/Card";


function formatDate(value) {
  if (!value) {
    return "—";
  }

  const date = new Date(value);

  if (Number.isNaN(date.getTime())) {
    return "—";
  }

  return new Intl.DateTimeFormat(
    "ru-RU",
    {
      day: "2-digit",
      month: "2-digit",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    },
  ).format(date);
}


function getTimeLeft(value) {
  if (!value) {
    return {
      days: 0,
      hours: 0,
      minutes: 0,
      expired: true,
    };
  }

  const expireDate = new Date(value);
  const now = new Date();

  const diff =
    expireDate.getTime() -
    now.getTime();

  if (
    Number.isNaN(
      expireDate.getTime(),
    ) ||
    diff <= 0
  ) {
    return {
      days: 0,
      hours: 0,
      minutes: 0,
      expired: true,
    };
  }

  const dayMs =
    1000 * 60 * 60 * 24;

  const hourMs =
    1000 * 60 * 60;

  const minuteMs =
    1000 * 60;

  return {
    days:
      Math.floor(
        diff / dayMs,
      ),

    hours:
      Math.floor(
        (diff % dayMs) /
          hourMs,
      ),

    minutes:
      Math.floor(
        (diff % hourMs) /
          minuteMs,
      ),

    expired: false,
  };
}


export default function SubscriptionPage() {
  const [
    subscription,
    setSubscription,
  ] = useState(null);

  const [
    loading,
    setLoading,
  ] = useState(true);

  const [
    error,
    setError,
  ] = useState("");

  const [
    refreshing,
    setRefreshing,
  ] = useState(false);

  const [
    devices,
    setDevices,
  ] = useState([]);

  const [
    devicesOpen,
    setDevicesOpen,
  ] = useState(false);

  const [
    devicesLoading,
    setDevicesLoading,
  ] = useState(false);

  const [
    devicesError,
    setDevicesError,
  ] = useState("");

  const [
    deletingDevice,
    setDeletingDevice,
  ] = useState("");

  const [
    renewing,
    setRenewing,
  ] = useState(false);


  // =======================================================
  // LOAD SUBSCRIPTION
  // =======================================================

  const loadSubscription =
    async (
      isRefresh = false,
    ) => {
      if (isRefresh) {
        setRefreshing(true);
      } else {
        setLoading(true);
      }

      setError("");

      try {
        const data =
          await getMiniAppProfile();

        setSubscription({
          plan:
            data.plan ||
            "Free",

          status:
            data.status ||
            "inactive",

          expireAt:
            data.expire ||
            null,

          trafficUsed:
            Number(
              data.traffic_used_gb ??
                0,
            ),

          trafficLimit:
            Number(
              data.traffic_limit_gb ??
                0,
            ),

          trafficUnlimited:
            Boolean(
              data.traffic_unlimited,
            ),

          deviceCount:
            Number(
              data.device_count ??
                0,
            ),

          deviceLimit:
            Number(
              data.device_limit ??
                1,
            ),

          subscriptionUrl:
            data.subscription_url ||
            "",

          remnawaveConnected:
            Boolean(
              data.remnawave_connected,
            ),
        });

      } catch (err) {
        console.error(
          "Ошибка загрузки подписки:",
          err,
        );

        setError(
          err instanceof Error
            ? err.message
            : "Не удалось загрузить подписку",
        );

      } finally {
        setLoading(false);
        setRefreshing(false);
      }
    };


  // =======================================================
  // LOAD DEVICES
  // =======================================================

  const loadDevices =
    async () => {
      try {
        setDevicesLoading(true);
        setDevicesError("");

        const data =
          await getMiniAppDevices();

        const loadedDevices =
          Array.isArray(
            data.devices
          )
            ? data.devices
            : [];

        setDevices(
          loadedDevices
        );

        setSubscription(
          (current) => {
            if (!current) {
              return current;
            }

            return {
              ...current,

              deviceCount:
                Number(
                  data.device_count ??
                    loadedDevices.length,
                ),

              deviceLimit:
                Number(
                  data.device_limit ??
                    current.deviceLimit,
                ),
            };
          },
        );

      } catch (err) {
        console.error(
          "Ошибка загрузки устройств:",
          err,
        );

        setDevicesError(
          err instanceof Error
            ? err.message
            : "Не удалось загрузить устройства",
        );

      } finally {
        setDevicesLoading(false);
      }
    };


  // =======================================================
  // OPEN DEVICES
  // =======================================================

  const handleDevicesOpen =
    async () => {
      const nextState =
        !devicesOpen;

      setDevicesOpen(
        nextState
      );

      if (
        nextState &&
        devices.length === 0
      ) {
        await loadDevices();
      }
    };


  // =======================================================
  // DELETE DEVICE
  // =======================================================

  const handleDeleteDevice =
    async (device) => {
      if (!device?.hwid) {
        alert(
          "У устройства отсутствует HWID",
        );

        return;
      }

      const confirmed =
        window.confirm(
          "Удалить это устройство?\n\n" +
          "После удаления устройство " +
          "потребуется подключить заново.",
        );

      if (!confirmed) {
        return;
      }

      try {
        setDeletingDevice(
          device.hwid
        );

        await deleteMiniAppDevice(
          device.hwid
        );

        setDevices(
          (current) =>
            current.filter(
              (item) =>
                item.hwid !==
                device.hwid,
            ),
        );

        setSubscription(
          (current) => {
            if (!current) {
              return current;
            }

            return {
              ...current,

              deviceCount:
                Math.max(
                  0,
                  current.deviceCount -
                    1,
                ),
            };
          },
        );

        await loadDevices();

      } catch (err) {
        console.error(
          "Ошибка удаления устройства:",
          err,
        );

        alert(
          err instanceof Error
            ? err.message
            : "Не удалось удалить устройство",
        );

      } finally {
        setDeletingDevice("");
      }
    };


  // =======================================================
  // RENEW SUBSCRIPTION
  // =======================================================

  const handleRenew =
    async () => {
      if (renewing) {
        return;
      }

      const confirmed =
        window.confirm(
          "Продлить подписку?\n\n" +
          "Подписка будет продлена " +
          "на новый период.",
        );

      if (!confirmed) {
        return;
      }

      try {
        setRenewing(true);

        const result =
          await renewMiniAppSubscription();

        await loadSubscription(
          true
        );

        alert(
          result?.message ||
            "Подписка успешно продлена",
        );

      } catch (err) {
        console.error(
          "Ошибка продления подписки:",
          err,
        );

        alert(
          err instanceof Error
            ? err.message
            : "Не удалось продлить подписку",
        );

      } finally {
        setRenewing(false);
      }
    };


  // =======================================================
  // INITIAL LOAD
  // =======================================================

  useEffect(() => {
    loadSubscription();
  }, []);


  // =======================================================
  // LOADING
  // =======================================================

  if (loading) {
    return (
      <div className="space-y-4">
        <section className="pt-3">
          <p className="text-[14px] text-white/40">
            Управление доступом
          </p>

          <h1 className="mt-1 text-[30px] font-bold tracking-[-1px]">
            Подписка
          </h1>
        </section>

        <Card className="p-8">
          <div className="flex flex-col items-center justify-center py-8">
            <motion.div
              animate={{
                rotate: 360,
              }}
              transition={{
                duration: 0.9,
                repeat: Infinity,
                ease: "linear",
              }}
            >
              <RefreshCw
                size={30}
                className="text-[#A66CFF]"
              />
            </motion.div>

            <p className="mt-4 text-[13px] text-white/40">
              Загружаем подписку...
            </p>
          </div>
        </Card>
      </div>
    );
  }


  // =======================================================
  // ERROR
  // =======================================================

  if (error) {
    return (
      <div className="space-y-4">
        <section className="pt-3">
          <p className="text-[14px] text-white/40">
            Управление доступом
          </p>

          <h1 className="mt-1 text-[30px] font-bold tracking-[-1px]">
            Подписка
          </h1>
        </section>

        <Card className="p-6">
          <div className="text-center">
            <div
              className="
                mx-auto
                flex
                h-14
                w-14
                items-center
                justify-center
                rounded-[18px]
                bg-[#6A0DAD]/25
                text-[#A66CFF]
              "
            >
              <TriangleAlert
                size={25}
              />
            </div>

            <h2 className="mt-4 text-[17px] font-semibold">
              Не удалось загрузить подписку
            </h2>

            <p className="mt-2 text-[12px] leading-5 text-white/40">
              {error}
            </p>

            <button
              type="button"
              onClick={() =>
                loadSubscription()
              }
              className="
                mt-5
                w-full
                rounded-[15px]
                bg-[#A66CFF]
                py-3
                text-[14px]
                font-semibold
                text-[#160b20]
                transition
                duration-200
                hover:bg-[#b784ff]
                active:scale-[0.985]
              "
            >
              Попробовать снова
            </button>
          </div>
        </Card>
      </div>
    );
  }


  if (!subscription) {
    return null;
  }


  // =======================================================
  // SUBSCRIPTION STATE
  // =======================================================

  const {
    days,
    hours,
    minutes,
    expired,
  } =
    getTimeLeft(
      subscription.expireAt,
    );


  const isActive =
    subscription.status ===
      "active" &&
    !expired;


  const canRenew =
    isActive &&
    days <= 3;


  const hasTrafficLimit =
    !subscription.trafficUnlimited &&
    subscription.trafficLimit > 0;


  const trafficPercent =
    hasTrafficLimit
      ? Math.min(
          100,
          Math.max(
            0,
            Math.round(
              (
                subscription.trafficUsed /
                subscription.trafficLimit
              ) *
                100,
            ),
          ),
        )
      : 0;


  // =======================================================
  // SUBSCRIPTION URL
  // =======================================================

  const handleCopy =
    async () => {
      if (
        !subscription.subscriptionUrl
      ) {
        return;
      }

      try {
        await navigator.clipboard.writeText(
          subscription.subscriptionUrl,
        );

        alert(
          "Ссылка скопирована",
        );

      } catch {
        alert(
          "Не удалось скопировать ссылку",
        );
      }
    };


  const handleOpen = () => {
    if (
      !subscription.subscriptionUrl
    ) {
      return;
    }

    window.open(
      subscription.subscriptionUrl,
      "_blank",
      "noopener,noreferrer",
    );
  };


  return (
    <div className="space-y-4">

      {/* ===================================================
          HEADER
      =================================================== */}

      <section className="pt-3">
        <div className="flex items-end justify-between">
          <div>
            <p className="text-[14px] text-white/40">
              Управление доступом
            </p>

            <h1 className="mt-1 text-[30px] font-bold tracking-[-1px]">
              Подписка
            </h1>
          </div>

          <motion.button
            type="button"
            disabled={
              refreshing ||
              renewing
            }
            onClick={() =>
              loadSubscription(
                true,
              )
            }
            whileTap={{
              scale: 0.92,
            }}
            className="
              flex
              h-10
              w-10
              items-center
              justify-center
              rounded-[13px]
              border
              border-[#A66CFF]/15
              bg-[#6A0DAD]/10
              text-[#A66CFF]
              disabled:opacity-50
            "
          >
            <motion.div
              animate={
                refreshing
                  ? {
                      rotate: 360,
                    }
                  : {
                      rotate: 0,
                    }
              }
              transition={
                refreshing
                  ? {
                      duration: 0.8,
                      repeat: Infinity,
                      ease: "linear",
                    }
                  : {}
              }
            >
              <RefreshCw
                size={17}
              />
            </motion.div>
          </motion.button>
        </div>
      </section>


      {/* ===================================================
          MAIN SUBSCRIPTION CARD
      =================================================== */}

      <Card className="p-5">
        <div className="flex items-start justify-between gap-4">
          <div>
            <p className="text-[13px] text-white/40">
              Текущий тариф
            </p>

            <div className="mt-2 flex items-center gap-2">
              <h2 className="text-[26px] font-bold">
                {subscription.plan}
              </h2>

              <span
                className={`
                  flex
                  items-center
                  gap-1
                  rounded-full
                  border
                  px-2.5
                  py-1
                  text-[11px]
                  font-semibold

                  ${
                    isActive
                      ? `
                        border-[#A66CFF]/30
                        bg-[#6A0DAD]/20
                        text-[#C9A4FF]
                      `
                      : `
                        border-white/10
                        bg-white/[0.04]
                        text-white/40
                      `
                  }
                `}
              >
                <ShieldCheck
                  size={13}
                />

                {isActive
                  ? "Активна"
                  : "Не активна"}
              </span>
            </div>
          </div>

          <div
            className="
              flex
              h-12
              w-12
              items-center
              justify-center
              rounded-[16px]
              bg-[#6A0DAD]/25
              text-[#A66CFF]
            "
          >
            <Crown size={24} />
          </div>
        </div>


        {/* REMNAWAVE ERROR */}

        {!subscription.remnawaveConnected && (
          <div
            className="
              mt-4
              rounded-[15px]
              border
              border-amber-400/15
              bg-amber-400/[0.05]
              px-4
              py-3
            "
          >
            <p className="text-[12px] leading-5 text-amber-200/70">
              Данные панели временно недоступны.
              Показана информация из аккаунта
              DriveProxy.
            </p>
          </div>
        )}


        {/* EXPIRE */}

        <div className="mt-5 grid grid-cols-2 gap-3">
          <div
            className="
              rounded-[16px]
              bg-white/[0.04]
              p-4
            "
          >
            <p className="text-[11px] text-white/35">
              Осталось
            </p>

            <p className="mt-1 text-[14px] font-semibold">
              {!subscription.expireAt
                ? "—"
                : expired
                  ? "Истекла"
                  : `${days} д. ${hours} ч.`}
            </p>
          </div>

          <div
            className="
              rounded-[16px]
              bg-white/[0.04]
              p-4
            "
          >
            <div className="flex items-center gap-2">
              <CalendarDays
                size={14}
                className="text-[#A66CFF]"
              />

              <p className="text-[11px] text-white/35">
                Действует до
              </p>
            </div>

            <p className="mt-1 text-[13px] font-semibold">
              {formatDate(
                subscription.expireAt,
              )}
            </p>
          </div>
        </div>


        {/* TRAFFIC */}

        <div className="mt-5">
          <div className="flex items-center justify-between">
            <span className="text-[14px] text-white/40">
              Трафик
            </span>

            <span className="text-[15px] font-semibold text-[#C69CFF]">
              {subscription.trafficUnlimited
                ? "Без ограничений"
                : hasTrafficLimit
                  ? `${subscription.trafficUsed} / ${subscription.trafficLimit} ГБ`
                  : `${subscription.trafficUsed} ГБ`}
            </span>
          </div>

          {hasTrafficLimit && (
            <div
              className="
                mt-3
                h-[8px]
                overflow-hidden
                rounded-full
                bg-[#A66CFF]/10
              "
            >
              <motion.div
                initial={{
                  width: 0,
                }}
                animate={{
                  width:
                    `${trafficPercent}%`,
                }}
                transition={{
                  duration: 0.8,
                  ease: "easeOut",
                }}
                className="
                  h-full
                  rounded-full
                  bg-gradient-to-r
                  from-[#6A0DAD]
                  to-[#A66CFF]
                  shadow-[0_0_16px_rgba(166,108,255,0.4)]
                "
              />
            </div>
          )}
        </div>


        {/* =================================================
            RENEW
        ================================================= */}

        {canRenew && (
          <div
            className="
              mt-5
              rounded-[17px]
              border
              border-[#A66CFF]/25
              bg-[#6A0DAD]/15
              p-4
            "
          >
            <div className="flex gap-3">
              <div
                className="
                  flex
                  h-10
                  w-10
                  shrink-0
                  items-center
                  justify-center
                  rounded-[13px]
                  bg-[#A66CFF]/15
                  text-[#C9A4FF]
                "
              >
                <Bell size={18} />
              </div>

              <div>
                <p className="text-[14px] font-semibold">
                  Подписка скоро закончится
                </p>

                <p className="mt-1 text-[12px] leading-5 text-white/40">
                  Осталось{" "}
                  {days} д.{" "}
                  {hours} ч.{" "}
                  {minutes} мин.
                </p>
              </div>
            </div>

            <button
              type="button"
              onClick={
                handleRenew
              }
              disabled={
                renewing
              }
              className="
                mt-4
                flex
                w-full
                items-center
                justify-center
                gap-2
                rounded-[15px]
                bg-[#A66CFF]
                py-3
                text-[14px]
                font-semibold
                text-[#160b20]
                transition
                duration-200

                hover:bg-[#b784ff]

                active:scale-[0.985]
                active:bg-[#9660eb]

                disabled:cursor-not-allowed
                disabled:opacity-50
              "
            >
              {renewing ? (
                <>
                  <motion.span
                    animate={{
                      rotate: 360,
                    }}
                    transition={{
                      duration: 0.8,
                      repeat: Infinity,
                      ease: "linear",
                    }}
                  >
                    <RefreshCw
                      size={15}
                    />
                  </motion.span>

                  Продлеваем...
                </>
              ) : (
                "Продлить подписку"
              )}
            </button>
          </div>
        )}
      </Card>


      {/* ===================================================
          SUBSCRIPTION LINK
      =================================================== */}

      <Card className="p-5">
        <div className="flex items-center gap-3">
          <div
            className="
              flex
              h-11
              w-11
              items-center
              justify-center
              rounded-[14px]
              bg-[#6A0DAD]/25
              text-[#A66CFF]
            "
          >
            <LinkIcon size={20} />
          </div>

          <div>
            <h2 className="text-[16px] font-semibold">
              Ссылка подписки
            </h2>

            <p className="mt-1 text-[12px] text-white/35">
              Используется для подключения
            </p>
          </div>
        </div>

        <div
          className="
            mt-4
            rounded-[16px]
            border
            border-white/[0.05]
            bg-white/[0.04]
            p-4
          "
        >
          <p
            className="
              break-all
              text-[12px]
              leading-5
              text-white/55
            "
          >
            {subscription.subscriptionUrl ||
              "Ссылка не выдана"}
          </p>
        </div>

        <div className="mt-3 grid grid-cols-2 gap-3">
          <button
            type="button"
            disabled={
              !subscription.subscriptionUrl
            }
            onClick={handleCopy}
            className="
              flex
              items-center
              justify-center
              gap-2
              rounded-[15px]
              border
              border-[#A66CFF]/15
              bg-[#6A0DAD]/10
              py-3
              text-[13px]
              font-medium
              text-[#C9A4FF]
              transition-all
              duration-200
              hover:border-[#A66CFF]/40
              hover:bg-[#6A0DAD]/20
              active:scale-[0.98]
              disabled:cursor-not-allowed
              disabled:opacity-35
            "
          >
            <Copy size={16} />

            Скопировать
          </button>

          <button
            type="button"
            disabled={
              !subscription.subscriptionUrl
            }
            onClick={handleOpen}
            className="
              flex
              items-center
              justify-center
              gap-2
              rounded-[15px]
              bg-[#A66CFF]
              py-3
              text-[13px]
              font-semibold
              text-[#160b20]
              transition-all
              duration-200
              hover:bg-[#b784ff]
              active:scale-[0.98]
              active:bg-[#9660eb]
              disabled:cursor-not-allowed
              disabled:opacity-35
            "
          >
            <ExternalLink
              size={16}
            />

            Открыть
          </button>
        </div>
      </Card>


      {/* ===================================================
          DEVICES
      =================================================== */}

      <Card className="overflow-hidden">
        <div className="p-5">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div
                className="
                  flex
                  h-11
                  w-11
                  items-center
                  justify-center
                  rounded-[14px]
                  bg-[#6A0DAD]/25
                  text-[#A66CFF]
                "
              >
                <MonitorSmartphone
                  size={21}
                />
              </div>

              <div>
                <h2 className="text-[16px] font-semibold">
                  Мои устройства
                </h2>

                <p className="mt-1 text-[12px] text-white/35">
                  Управление подключениями
                </p>
              </div>
            </div>

            <div
              className="
                rounded-full
                border
                border-[#A66CFF]/20
                bg-[#6A0DAD]/20
                px-3
                py-1
                text-[12px]
                font-semibold
                text-[#C9A4FF]
              "
            >
              {subscription.deviceCount}
              /
              {subscription.deviceLimit}
            </div>
          </div>
        </div>


        <button
          type="button"
          onClick={
            handleDevicesOpen
          }
          className="
            group
            flex
            w-full
            items-center
            justify-between
            border-t
            border-white/[0.05]
            px-5
            py-4
            text-left
            transition-all
            duration-200
            hover:bg-white/[0.06]
            active:bg-[#A66CFF]/10
          "
        >
          <div>
            <p className="text-[15px] font-medium">
              Управление устройствами
            </p>

            <p className="mt-1 text-[12px] text-white/35">
              Подключено{" "}
              {subscription.deviceCount}{" "}
              из{" "}
              {subscription.deviceLimit}
            </p>
          </div>

          <motion.div
            animate={{
              rotate:
                devicesOpen
                  ? 90
                  : 0,
            }}
            transition={{
              duration: 0.2,
            }}
          >
            <ChevronRight
              size={20}
              className="text-[#A66CFF]/70"
            />
          </motion.div>
        </button>


        {devicesOpen && (
          <motion.div
            initial={{
              opacity: 0,
              height: 0,
            }}
            animate={{
              opacity: 1,
              height: "auto",
            }}
            transition={{
              duration: 0.22,
            }}
            className="
              overflow-hidden
              border-t
              border-white/[0.05]
            "
          >
            <div className="space-y-3 p-5">

              {/* DEVICE LOADING */}

              {devicesLoading && (
                <div className="flex items-center justify-center gap-2 py-5 text-[12px] text-white/40">
                  <motion.div
                    animate={{
                      rotate: 360,
                    }}
                    transition={{
                      duration: 0.8,
                      repeat: Infinity,
                      ease: "linear",
                    }}
                  >
                    <RefreshCw
                      size={16}
                    />
                  </motion.div>

                  Загружаем устройства...
                </div>
              )}


              {/* DEVICE ERROR */}

              {!devicesLoading &&
                devicesError && (
                  <div
                    className="
                      rounded-[14px]
                      border
                      border-red-400/15
                      bg-red-400/[0.05]
                      p-3
                    "
                  >
                    <p className="text-[12px] text-red-200/70">
                      {devicesError}
                    </p>

                    <button
                      type="button"
                      onClick={
                        loadDevices
                      }
                      className="
                        mt-3
                        text-[12px]
                        font-medium
                        text-[#A66CFF]
                      "
                    >
                      Попробовать снова
                    </button>
                  </div>
                )}


              {/* EMPTY */}

              {!devicesLoading &&
                !devicesError &&
                devices.length ===
                  0 && (
                  <div
                    className="
                      rounded-[14px]
                      bg-white/[0.035]
                      px-4
                      py-5
                      text-center
                    "
                  >
                    <MonitorSmartphone
                      size={25}
                      className="
                        mx-auto
                        text-white/25
                      "
                    />

                    <p className="mt-3 text-[13px] font-medium">
                      Устройств пока нет
                    </p>

                    <p className="mt-1 text-[11px] leading-5 text-white/35">
                      Устройство появится
                      после подключения
                      подписки через клиент,
                      поддерживающий HWID.
                    </p>
                  </div>
                )}


              {/* DEVICE LIST */}

              {!devicesLoading &&
                !devicesError &&
                devices.map(
                  (
                    device,
                    index,
                  ) => (
                    <div
                      key={
                        device.hwid ||
                        device.id ||
                        index
                      }
                      className="
                        rounded-[15px]
                        border
                        border-white/[0.05]
                        bg-white/[0.035]
                        p-4
                      "
                    >
                      <div className="flex items-center gap-3">
                        <div
                          className="
                            flex
                            h-10
                            w-10
                            shrink-0
                            items-center
                            justify-center
                            rounded-[13px]
                            bg-[#6A0DAD]/25
                            text-[#A66CFF]
                          "
                        >
                          <MonitorSmartphone
                            size={19}
                          />
                        </div>

                        <div className="min-w-0">
                          <p className="truncate text-[14px] font-semibold">
                            {device.device_model ||
                              device.platform ||
                              `Устройство ${index + 1}`}
                          </p>

                          <p className="mt-1 truncate text-[11px] text-white/35">
                            {device.os_version ||
                              device.user_agent ||
                              "Информация об устройстве недоступна"}
                          </p>
                        </div>
                      </div>


                      {device.hwid && (
                        <div
                          className="
                            mt-3
                            rounded-[12px]
                            bg-black/10
                            px-3
                            py-2
                          "
                        >
                          <p className="text-[10px] text-white/30">
                            HWID
                          </p>

                          <p className="mt-1 truncate text-[11px] text-white/50">
                            {device.hwid}
                          </p>
                        </div>
                      )}


                      {device.hwid && (
                        <button
                          type="button"
                          disabled={
                            deletingDevice ===
                            device.hwid
                          }
                          onClick={() =>
                            handleDeleteDevice(
                              device
                            )
                          }
                          className="
                            mt-3
                            flex
                            w-full
                            items-center
                            justify-center
                            gap-2
                            rounded-[12px]
                            border
                            border-red-400/15
                            bg-red-400/[0.04]
                            py-2.5
                            text-[12px]
                            font-medium
                            text-red-300/80
                            transition-all
                            duration-200

                            hover:border-red-400/30
                            hover:bg-red-400/[0.08]

                            active:scale-[0.985]

                            disabled:cursor-not-allowed
                            disabled:opacity-40
                          "
                        >
                          {deletingDevice ===
                          device.hwid ? (
                            <>
                              <motion.span
                                animate={{
                                  rotate: 360,
                                }}
                                transition={{
                                  duration: 0.8,
                                  repeat:
                                    Infinity,
                                  ease:
                                    "linear",
                                }}
                              >
                                <RefreshCw
                                  size={14}
                                />
                              </motion.span>

                              Удаляем...
                            </>
                          ) : (
                            "Удалить устройство"
                          )}
                        </button>
                      )}
                    </div>
                  ),
                )}
            </div>
          </motion.div>
        )}
      </Card>
    </div>
  );
}