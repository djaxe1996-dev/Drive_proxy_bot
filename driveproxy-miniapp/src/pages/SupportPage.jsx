import {
  Headphones,
  MessageCircle,
  ShieldAlert,
} from "lucide-react";

import Card from "../components/Card";

export default function SupportPage() {
  const handleSupport = () => {
    window.open(
      "https://t.me/djaxe96",
      "_blank",
      "noopener,noreferrer",
    );
  };

  return (
    <div className="space-y-4">
      <section className="pt-2">
        <p className="text-[12px] text-white/35">
          Помощь и поддержка
        </p>

        <h1 className="mt-1 text-[27px] font-bold tracking-[-0.8px]">
          Поддержка
        </h1>
      </section>

      <Card className="p-5">
        <div
          className="
            flex h-12 w-12
            items-center justify-center
            rounded-[16px]
            bg-[#6A0DAD]/25
            text-[#A66CFF]
          "
        >
          <Headphones size={23} />
        </div>

        <h2 className="mt-4 text-[22px] font-semibold">
          Нужна помощь?
        </h2>

        <p className="mt-2 text-[14px] leading-5 text-white/40">
          Если возникли проблемы с подключением,
          подпиской или работой VPN — напишите
          в поддержку.
        </p>

        <button
          type="button"
          onClick={handleSupport}
          className="
            mt-5
            flex w-full
            items-center
            justify-center
            gap-2
            rounded-[15px]
            bg-[#A66CFF]
            py-3
            text-[13px]
            font-semibold
            text-[#160b20]
            transition
            active:scale-[0.98]
          "
        >
          <MessageCircle size={18} />
          Написать в поддержку
        </button>
      </Card>

      <Card className="p-5">
        <div className="flex items-center gap-3">
          <div
            className="
              flex h-10 w-10
              items-center justify-center
              rounded-[14px]
              bg-[#6A0DAD]/25
              text-[#A66CFF]
            "
          >
            <ShieldAlert size={19} />
          </div>

          <div>
            <h3 className="text-[16px] font-semibold">
              VPN не работает?
            </h3>

            <p className="mt-1 text-[14px] text-white/35">
              Попробуйте обновить подписку
              и выбрать другой сервер.
            </p>
          </div>
        </div>
      </Card>
    </div>
  );
}