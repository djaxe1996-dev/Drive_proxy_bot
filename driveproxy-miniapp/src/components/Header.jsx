import { useState } from "react";

import {
  AnimatePresence,
  motion,
} from "framer-motion";

import {
  Bell,
  ChevronDown,
  ChevronRight,
  Crown,
  Headphones,
  Home,
  Info,
  LogOut,
  Menu,
  User,
  X,
} from "lucide-react";

import AppLogo from "./AppLogo";

const menuItems = [
  {
    id: "home",
    title: "Главная",
    subtitle: "Статус и быстрые действия",
    icon: Home,
  },
  {
    id: "subscription",
    title: "Подписка",
    subtitle: "Тариф, ссылка и устройства",
    icon: Crown,
  },
  {
    id: "support",
    title: "Поддержка",
    subtitle: "Помощь в Telegram",
    icon: Headphones,
  },
  {
    id: "info",
    title: "Информация",
    subtitle: "Правила и контакты",
    icon: Info,
  },
  {
    id: "profile",
    title: "Профиль",
    subtitle: "Аккаунт и настройки",
    icon: User,
  },
];

export default function Header({
  activeTab,
  onNavigate,
}) {
  const [
    menuOpen,
    setMenuOpen,
  ] = useState(false);

  const handleNavigate = (id) => {
    onNavigate?.(id);
    setMenuOpen(false);
  };

  const handleExit = () => {
    const webApp =
      window.Telegram?.WebApp;

    if (webApp?.close) {
      webApp.close();
      return;
    }

    alert(
      "Выход доступен при открытии Mini App через Telegram.",
    );
  };

  return (
    <>
      <header
        className="
          sticky
          top-0
          z-40
          border-b
          border-white/[0.06]
          bg-[#08090f]/88
          backdrop-blur-xl
        "
      >
        <div
          className="
            mx-auto
            flex
            h-[72px]
            w-full
            max-w-[440px]
            items-center
            justify-between
            px-4
          "
        >
          <AppLogo />

          <div className="flex items-center gap-2">
            <button
              type="button"
              aria-label="Уведомления"
              className="
                flex
                h-10
                w-10
                items-center
                justify-center
                rounded-[12px]
                border
                border-white/[0.08]
                bg-white/[0.04]
                text-violet-200
                transition
                active:scale-95
              "
            >
              <Bell size={18} />
            </button>

            <button
              type="button"
              aria-label="Выбор языка"
              className="
                flex
                h-10
                items-center
                gap-2
                rounded-[12px]
                border
                border-white/[0.08]
                bg-white/[0.04]
                px-3
                text-[13px]
                font-medium
              "
            >
              🇷🇺

              <span>RU</span>

              <ChevronDown
                size={14}
                className="text-violet-300"
              />
            </button>

            <button
              type="button"
              aria-label="Открыть меню"
              onClick={() =>
                setMenuOpen(true)
              }
              className="
                flex
                h-10
                w-10
                items-center
                justify-center
                rounded-[12px]
                text-violet-300
                transition
                active:scale-95
              "
            >
              <Menu size={23} />
            </button>
          </div>
        </div>
      </header>

      <AnimatePresence>
        {menuOpen && (
          <motion.div
            className="
              fixed
              inset-0
              z-[70]
              bg-black/52
              backdrop-blur-sm
            "
            initial={{
              opacity: 0,
            }}
            animate={{
              opacity: 1,
            }}
            exit={{
              opacity: 0,
            }}
            onClick={() =>
              setMenuOpen(false)
            }
          >
            <motion.aside
              role="dialog"
              aria-modal="true"
              aria-label="Меню"
              className="
                absolute
                bottom-0
                left-1/2
                max-h-[86vh]
                w-full
                max-w-[440px]
                -translate-x-1/2
                overflow-hidden
                rounded-t-[26px]
                border
                border-white/[0.08]
                bg-[#10121a]/98
                shadow-[0_-24px_60px_rgba(0,0,0,0.46)]
              "
              initial={{
                y: 34,
                opacity: 0,
              }}
              animate={{
                y: 0,
                opacity: 1,
              }}
              exit={{
                y: 34,
                opacity: 0,
              }}
              transition={{
                duration: 0.2,
                ease: "easeOut",
              }}
              onClick={(event) =>
                event.stopPropagation()
              }
            >
              <div className="mx-auto mt-3 h-1.5 w-10 rounded-full bg-white/18" />

              <div className="flex items-center justify-between px-5 pb-3 pt-4">
                <div>
                  <div className="text-[20px] font-bold">
                    Меню
                  </div>

                  <div className="mt-1 text-[12px] text-white/40">
                    Быстрый доступ к разделам
                  </div>
                </div>

                <button
                  type="button"
                  aria-label="Закрыть меню"
                  onClick={() =>
                    setMenuOpen(false)
                  }
                  className="
                    flex
                    h-10
                    w-10
                    items-center
                    justify-center
                    rounded-[13px]
                    bg-white/[0.05]
                    text-white/60
                    transition
                    active:scale-95
                  "
                >
                  <X size={20} />
                </button>
              </div>

              <div className="max-h-[calc(86vh-102px)] overflow-y-auto px-4 pb-5">
                <div className="overflow-hidden rounded-[18px] border border-white/[0.06] bg-white/[0.035]">
                  {menuItems.map(
                    (item, index) => {
                      const Icon = item.icon;
                      const active =
                        activeTab === item.id;

                      return (
                        <button
                          key={item.id}
                          type="button"
                          onClick={() =>
                            handleNavigate(
                              item.id,
                            )
                          }
                          className={`
                            flex
                            w-full
                            items-center
                            justify-between
                            gap-3
                            px-4
                            py-3.5
                            text-left
                            transition
                            active:bg-violet-300/10
                            ${
                              active
                                ? "bg-violet-300/10"
                                : "hover:bg-white/[0.045]"
                            }
                            ${
                              index !==
                              menuItems.length - 1
                                ? "border-b border-white/[0.055]"
                                : ""
                            }
                          `}
                        >
                          <div className="flex min-w-0 items-center gap-3">
                            <div
                              className={`
                                flex
                                h-10
                                w-10
                                shrink-0
                                items-center
                                justify-center
                                rounded-[13px]
                                ${
                                  active
                                    ? "bg-violet-300/16 text-violet-100"
                                    : "bg-white/[0.055] text-white/58"
                                }
                              `}
                            >
                              <Icon size={19} />
                            </div>

                            <div className="min-w-0">
                              <div className="truncate text-[15px] font-semibold">
                                {item.title}
                              </div>

                              <div className="mt-0.5 truncate text-[12px] text-white/38">
                                {item.subtitle}
                              </div>
                            </div>
                          </div>

                          <ChevronRight
                            size={18}
                            className={
                              active
                                ? "text-violet-200"
                                : "text-white/25"
                            }
                          />
                        </button>
                      );
                    },
                  )}
                </div>

                <button
                  type="button"
                  onClick={handleExit}
                  className="
                    mt-4
                    flex
                    w-full
                    items-center
                    justify-center
                    gap-2
                    rounded-[16px]
                    border
                    border-red-300/14
                    bg-red-400/[0.07]
                    py-3.5
                    text-[14px]
                    font-semibold
                    text-red-200
                    transition
                    hover:bg-red-400/[0.1]
                    active:scale-[0.985]
                  "
                >
                  <LogOut size={18} />
                  Выйти
                </button>
              </div>
            </motion.aside>
          </motion.div>
        )}
      </AnimatePresence>
    </>
  );
}
