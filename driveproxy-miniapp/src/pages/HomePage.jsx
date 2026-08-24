import {
  useEffect,
  useState,
} from "react";

import { motion } from "framer-motion";

import {
  CalendarDays,
  ChevronRight,
  CircleCheck,
  Crown,
  Headphones,
  Laptop,
  Plus,
  RefreshCw,
  ShieldCheck,
  TriangleAlert,
  Wifi,
} from "lucide-react";

import {
  getMiniAppProfile,
} from "../api/miniapp";

import Card from "../components/Card";

function getProfileName(profile) {
  const fullName = [
    profile?.first_name,
    profile?.last_name,
  ]
    .filter(Boolean)
    .join(" ");

  return (
    fullName ||
    profile?.username ||
    "пользователь"
  );
}

function formatDate(value) {
  if (!value) {
    return "Нет данных";
  }

  const date = new Date(value);

  if (Number.isNaN(date.getTime())) {
    return "Нет данных";
  }

  return new Intl.DateTimeFormat(
    "ru-RU",
    {
      day: "2-digit",
      month: "2-digit",
      year: "numeric",
    },
  ).format(date);
}

function normalizeProfile(data) {
  const trafficUsed = Number(
    data?.traffic_used_gb ?? 0,
  );

  const trafficLimit = Number(
    data?.traffic_limit_gb ?? 0,
  );

  return {
    name: getProfileName(data),
    plan: data?.plan || "Free",
    status: data?.status || "inactive",
    trafficUsed,
    trafficLimit,
    trafficUnlimited:
      Boolean(data?.traffic_unlimited) ||
      trafficLimit <= 0,
    devices: Number(
      data?.device_count ?? 0,
    ),
    deviceLimit: Number(
      data?.device_limit ?? 1,
    ),
    expire: data?.expire || null,
    remnawaveConnected: Boolean(
      data?.remnawave_connected,
    ),
  };
}

function StatusPill({
  active,
}) {
  return (
    <span
      className={`
        inline-flex
        items-center
        gap-1.5
        rounded-full
        border
        px-3
        py-1.5
        text-[12px]
        font-semibold
        ${
          active
            ? "border-emerald-300/20 bg-emerald-400/10 text-emerald-200"
            : "border-amber-300/20 bg-amber-400/10 text-amber-200"
        }
      `}
    >
      <CircleCheck size={14} />
      {active
        ? "Подписка активна"
        : "Подписка не активна"}
    </span>
  );
}

function HeroPanel({
  onNavigate,
  user,
}) {
  const hasTrafficLimit =
    !user.trafficUnlimited &&
    user.trafficLimit > 0;

  const trafficPercent =
    hasTrafficLimit
      ? Math.min(
          100,
          Math.max(
            0,
            Math.round(
              (
                user.trafficUsed /
                user.trafficLimit
              ) *
                100,
            ),
          ),
        )
      : 0;

  const isActive =
    user.status === "active";

  return (
    <section
      className="
        overflow-hidden
        rounded-[22px]
        border
        border-white/[0.08]
        bg-[linear-gradient(145deg,rgba(17,19,27,0.96),rgba(18,22,32,0.96)_52%,rgba(37,27,62,0.94))]
        p-5
        shadow-[0_18px_46px_rgba(0,0,0,0.32)]
      "
    >
      <div className="flex items-start justify-between gap-4">
        <div>
          <StatusPill
            active={isActive}
          />

          <h1
            className="
              mt-4
              text-[28px]
              font-bold
              leading-tight
            "
          >
            Привет, {user.name}
          </h1>

          <p className="mt-2 max-w-[270px] text-[14px] leading-5 text-white/55">
            VPN готов к работе. Проверьте устройство или откройте подписку за пару нажатий.
          </p>
        </div>

        <div
          className="
            flex
            h-12
            w-12
            shrink-0
            items-center
            justify-center
            rounded-[17px]
            bg-cyan-400/12
            text-cyan-200
          "
        >
          <Wifi size={25} />
        </div>
      </div>

      <div className="mt-5 grid grid-cols-2 gap-3">
        <div className="rounded-[16px] bg-white/[0.045] p-4">
          <div className="flex items-center gap-2 text-[12px] text-white/40">
            <Crown size={15} />
            Тариф
          </div>
          <div className="mt-2 text-[20px] font-semibold">
            {user.plan}
          </div>
        </div>

        <div className="rounded-[16px] bg-white/[0.045] p-4">
          <div className="flex items-center gap-2 text-[12px] text-white/40">
            <CalendarDays size={15} />
            До
          </div>
          <div className="mt-2 text-[20px] font-semibold">
            {formatDate(user.expire)}
          </div>
        </div>
      </div>

      <div className="mt-5">
        <div className="flex items-center justify-between text-[13px]">
          <span className="text-white/45">
            Трафик
          </span>
          <span className="font-semibold text-violet-200">
            {user.trafficUnlimited
              ? `${user.trafficUsed} ГБ`
              : `${user.trafficUsed} / ${user.trafficLimit} ГБ`}
          </span>
        </div>

        {hasTrafficLimit && (
          <div className="mt-3 h-2 overflow-hidden rounded-full bg-white/[0.08]">
            <motion.div
              initial={{
                width: 0,
              }}
              animate={{
                width: `${trafficPercent}%`,
              }}
              transition={{
                duration: 0.75,
                ease: "easeOut",
              }}
              className="
                h-full
                rounded-full
                bg-gradient-to-r
                from-cyan-300
                to-violet-400
              "
            />
          </div>
        )}
      </div>

      <button
        type="button"
        onClick={() =>
          onNavigate?.("subscription")
        }
        className="
          mt-5
          flex
          min-h-[54px]
          w-full
          items-center
          justify-center
          gap-2
          rounded-[16px]
          bg-violet-300
          px-5
          text-[14px]
          font-semibold
          text-[#12131b]
          shadow-[0_14px_34px_rgba(167,139,250,0.22)]
          transition
          hover:bg-violet-200
          active:scale-[0.985]
        "
      >
        <Plus size={18} />
        Открыть подписку
      </button>
    </section>
  );
}

function DeviceCard({
  onNavigate,
  user,
}) {
  const isFull =
    user.devices >= user.deviceLimit;

  return (
    <button
      type="button"
      onClick={() =>
        onNavigate?.("subscription")
      }
      className="w-full text-left"
    >
      <Card className="p-4 transition hover:border-violet-300/20 hover:bg-[#151824] active:scale-[0.99]">
        <div className="flex items-center justify-between gap-3">
          <div className="flex min-w-0 items-center gap-3">
            <div
              className="
                flex
                h-11
                w-11
                shrink-0
                items-center
                justify-center
                rounded-[14px]
                bg-cyan-400/10
                text-cyan-200
              "
            >
              <Laptop size={20} />
            </div>

            <div className="min-w-0">
              <div className="truncate text-[16px] font-semibold">
                Устройства
              </div>

              <div className="mt-1 text-[12px] text-white/40">
                {user.devices} из {user.deviceLimit} подключено
              </div>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <span
              className={`
                rounded-full
                px-2.5
                py-1
                text-[11px]
                font-semibold
                ${
                  isFull
                    ? "bg-amber-300/10 text-amber-200"
                    : "bg-emerald-400/10 text-emerald-200"
                }
              `}
            >
              {isFull
                ? "Лимит"
                : "Есть место"}
            </span>

            <ChevronRight
              size={18}
              className="text-white/35"
            />
          </div>
        </div>
      </Card>
    </button>
  );
}

const quickActions = [
  {
    icon: Crown,
    title: "Управление подпиской",
    subtitle: "Ссылка, срок и устройства",
    target: "subscription",
  },
  {
    icon: Headphones,
    title: "Поддержка",
    subtitle: "Помощь в Telegram",
    target: "support",
  },
];

function QuickActions({
  onNavigate,
}) {
  return (
    <Card className="overflow-hidden">
      {quickActions.map(
        (item, index) => {
          const Icon = item.icon;

          return (
            <button
              key={item.title}
              type="button"
              onClick={() =>
                onNavigate?.(item.target)
              }
              className={`
                group
                flex
                w-full
                items-center
                justify-between
                px-4
                py-4
                text-left
                transition
                hover:bg-white/[0.045]
                active:bg-violet-300/10
                ${
                  index !== quickActions.length - 1
                    ? "border-b border-white/[0.06]"
                    : ""
                }
              `}
            >
              <div className="flex min-w-0 items-center gap-3">
                <div
                  className="
                    flex
                    h-10
                    w-10
                    shrink-0
                    items-center
                    justify-center
                    rounded-[13px]
                    bg-violet-400/10
                    text-violet-200
                  "
                >
                  <Icon size={20} />
                </div>

                <div className="min-w-0">
                  <div className="truncate text-[15px] font-semibold">
                    {item.title}
                  </div>

                  <div className="mt-1 truncate text-[12px] text-white/40">
                    {item.subtitle}
                  </div>
                </div>
              </div>

              <ChevronRight
                size={18}
                className="text-white/30 transition group-hover:text-violet-200"
              />
            </button>
          );
        },
      )}
    </Card>
  );
}

export default function HomePage({
  onNavigate,
}) {
  const [
    user,
    setUser,
  ] = useState(null);

  const [
    loading,
    setLoading,
  ] = useState(true);

  const [
    error,
    setError,
  ] = useState("");

  const loadProfile = async () => {
    try {
      setLoading(true);
      setError("");

      const data =
        await getMiniAppProfile();

      setUser(
        normalizeProfile(data),
      );

    } catch (err) {
      console.error(
        "Ошибка загрузки профиля:",
        err,
      );

      setError(
        err instanceof Error
          ? err.message
          : "Не удалось загрузить профиль",
      );

    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadProfile();
  }, []);

  if (loading) {
    return (
      <Card className="p-8">
        <div className="flex flex-col items-center justify-center py-10">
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
              className="text-violet-300"
            />
          </motion.div>

          <p className="mt-4 text-[13px] text-white/40">
            Загружаем данные...
          </p>
        </div>
      </Card>
    );
  }

  if (error) {
    return (
      <Card className="p-6">
        <div className="text-center">
          <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-[18px] bg-amber-400/10 text-amber-200">
            <TriangleAlert size={25} />
          </div>

          <h1 className="mt-4 text-[18px] font-semibold">
            Не удалось открыть Mini App
          </h1>

          <p className="mt-2 text-[12px] leading-5 text-white/40">
            {error}
          </p>

          <button
            type="button"
            onClick={loadProfile}
            className="mt-5 w-full rounded-[15px] bg-violet-300 py-3 text-[14px] font-semibold text-[#12131b] transition active:scale-[0.985]"
          >
            Попробовать снова
          </button>
        </div>
      </Card>
    );
  }

  if (!user) {
    return null;
  }

  return (
    <div className="space-y-4">
      <HeroPanel
        onNavigate={onNavigate}
        user={user}
      />

      <DeviceCard
        onNavigate={onNavigate}
        user={user}
      />

      {!user.remnawaveConnected && (
        <Card className="p-4">
          <div className="flex items-start gap-3">
            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-[13px] bg-amber-400/10 text-amber-200">
              <TriangleAlert size={19} />
            </div>

            <div>
              <div className="text-[14px] font-semibold">
                Данные подписки ограничены
              </div>

              <p className="mt-1 text-[12px] leading-5 text-white/42">
                Не удалось получить актуальные данные Remnawave. Проверьте раздел подписки или обратитесь в поддержку.
              </p>
            </div>
          </div>
        </Card>
      )}

      <QuickActions
        onNavigate={onNavigate}
      />

      <Card className="p-4">
        <div className="flex items-start gap-3">
          <div
            className="
              flex
              h-10
              w-10
              shrink-0
              items-center
              justify-center
              rounded-[13px]
              bg-emerald-400/10
              text-emerald-200
            "
          >
            <ShieldCheck size={19} />
          </div>

          <div>
            <div className="text-[14px] font-semibold">
              Быстрая проверка
            </div>

            <p className="mt-1 text-[12px] leading-5 text-white/42">
              Если VPN не подключается, обновите ссылку подписки и выберите другой сервер в клиенте.
            </p>
          </div>
        </div>
      </Card>
    </div>
  );
}
