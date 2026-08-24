import { motion } from "framer-motion";

import {
  Crown,
  Headphones,
  Home,
  User,
} from "lucide-react";

const navItems = [
  {
    id: "home",
    title: "Главная",
    icon: Home,
  },
  {
    id: "subscription",
    title: "Подписка",
    icon: Crown,
  },
  {
    id: "support",
    title: "Поддержка",
    icon: Headphones,
  },
  {
    id: "profile",
    title: "Профиль",
    icon: User,
  },
];

export default function BottomNavigation({
  activeTab,
  onChange,
}) {
  const activeIndex = navItems.findIndex(
    (item) => item.id === activeTab,
  );

  const hasActiveItem =
    activeIndex >= 0;

  return (
    <nav
      className="
        fixed
        bottom-3
        left-1/2
        z-50
        w-[calc(100%-24px)]
        max-w-[416px]
        -translate-x-1/2
        rounded-[20px]
        border
        border-white/[0.08]
        bg-[#10121a]/96
        p-1.5
        shadow-[0_16px_40px_rgba(0,0,0,0.45)]
        backdrop-blur-xl
      "
    >
      <div className="relative">
        {hasActiveItem && (
          <motion.div
            className="
              absolute
              left-0
              top-0
              h-full
              w-1/4
              rounded-[14px]
              bg-violet-500/18
              shadow-[inset_0_0_0_1px_rgba(167,139,250,0.16)]
            "
            animate={{
              x: `${activeIndex * 100}%`,
            }}
            transition={{
              type: "spring",
              stiffness: 360,
              damping: 30,
              mass: 0.8,
            }}
          />
        )}

        <div className="relative z-10 grid grid-cols-4 gap-1">
          {navItems.map((item) => {
            const Icon = item.icon;
            const active =
              activeTab === item.id;

            return (
              <motion.button
                key={item.id}
                type="button"
                onClick={() =>
                  onChange(item.id)
                }
                whileTap={{
                  scale: 0.95,
                }}
                className="
                  relative
                  flex
                  min-h-[58px]
                  flex-col
                  items-center
                  justify-center
                  rounded-[14px]
                  text-[10px]
                  font-medium
                "
              >
                <motion.div
                  animate={{
                    scale: active
                      ? 1.08
                      : 1,
                    y: active
                      ? -1
                      : 0,
                  }}
                  transition={{
                    duration: 0.18,
                  }}
                  className="relative z-10"
                >
                  <Icon
                    size={20}
                    className={
                      active
                        ? "text-violet-300"
                        : "text-white/40"
                    }
                  />
                </motion.div>

                <span
                  className={`
                    relative
                    z-10
                    mt-1
                    transition-colors
                    duration-200
                    ${
                      active
                        ? "text-violet-200"
                        : "text-white/35"
                    }
                  `}
                >
                  {item.title}
                </span>
              </motion.button>
            );
          })}
        </div>
      </div>
    </nav>
  );
}
