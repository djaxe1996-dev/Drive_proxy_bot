import {
  useEffect,
  useState,
} from "react";

import {
  Bell,
  Globe2,
  RefreshCw,
  ShieldCheck,
  TriangleAlert,
  User,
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
    "Пользователь"
  );
}

function getProfileItems(profile) {
  return [
    {
      icon: ShieldCheck,
      title: "Текущий тариф",
      value: profile?.plan || "Free",
    },
    {
      icon: Globe2,
      title: "Язык",
      value: "Русский",
    },
    {
      icon: Bell,
      title: "Уведомления",
      value: "Включены",
    },
  ];
}

export default function ProfilePage() {
  const [
    profile,
    setProfile,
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

      setProfile(data);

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
          <RefreshCw
            size={30}
            className="animate-spin text-violet-300"
          />

          <p className="mt-4 text-[13px] text-white/40">
            Загружаем профиль...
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
            Не удалось загрузить профиль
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

  const items =
    getProfileItems(profile);

  return (
    <div className="space-y-4">
      <section className="pt-3">
        <p className="text-[14px] text-white/40">
          Аккаунт и настройки
        </p>

        <h1 className="mt-1 text-[30px] font-bold">
          Профиль
        </h1>
      </section>

      <Card className="p-5">
        <div className="flex items-center gap-4">
          <div className="flex h-14 w-14 items-center justify-center rounded-[18px] bg-violet-400/12 text-violet-200">
            <User size={28} />
          </div>

          <div className="min-w-0">
            <h2 className="truncate text-[20px] font-semibold">
              {getProfileName(profile)}
            </h2>

            <p className="mt-1 truncate text-[13px] text-white/40">
              {profile?.username
                ? `@${profile.username}`
                : "Telegram Mini App"}
            </p>
          </div>
        </div>
      </Card>

      <Card className="overflow-hidden">
        {items.map(
          (item, index) => {
            const Icon = item.icon;

            return (
              <div
                key={item.title}
                className={`
                  flex
                  items-center
                  justify-between
                  gap-3
                  px-4
                  py-4
                  ${
                    index !== items.length - 1
                      ? "border-b border-white/[0.06]"
                      : ""
                  }
                `}
              >
                <div className="flex items-center gap-3">
                  <div className="flex h-10 w-10 items-center justify-center rounded-[13px] bg-cyan-400/10 text-cyan-200">
                    <Icon size={19} />
                  </div>

                  <div className="text-[15px] font-semibold">
                    {item.title}
                  </div>
                </div>

                <div className="text-[13px] text-white/45">
                  {item.value}
                </div>
              </div>
            );
          },
        )}
      </Card>
    </div>
  );
}
