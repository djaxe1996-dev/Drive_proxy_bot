import {
  CreditCard,
  Clock3,
  WalletCards,
} from "lucide-react";

import Card from "../components/Card";

export default function BalancePage() {
  return (
    <div className="space-y-4">
      {/* Заголовок */}
      <section className="pt-3">
        <p className="text-[14px] text-white/40">
          Платежи и операции
        </p>

        <h1
          className="
            mt-1
            text-[30px]
            font-bold
            tracking-[-1px]
          "
        >
          Баланс
        </h1>
      </section>

      {/* Основной баланс */}
      <Card className="p-5">
        <div className="flex items-center justify-between">
          <div>
            <p className="text-[13px] text-white/40">
              Текущий баланс
            </p>

            <h2 className="mt-2 text-[30px] font-bold">
              0.00 ₽
            </h2>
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
            <WalletCards size={24} />
          </div>
        </div>

        <button
          type="button"
          disabled
          className="
            mt-5
            flex
            w-full
            cursor-not-allowed
            items-center
            justify-center
            gap-2
            rounded-[15px]
            bg-[#A66CFF]/30
            py-3
            text-[14px]
            font-semibold
            text-white/35
          "
        >
          <CreditCard size={18} />
          Пополнить баланс
        </button>
      </Card>

      {/* Заглушка */}
      <Card className="p-6 text-center">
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
          <Clock3 size={25} />
        </div>

        <h2 className="mt-4 text-[22px] font-semibold">
          Раздел в разработке
        </h2>

        <p
          className="
            mx-auto
            mt-2
            max-w-[290px]
            text-[14px]
            leading-6
            text-white/40
          "
        >
          Здесь появятся пополнение баланса,
          история платежей и операции по
          подписке.
        </p>

        <div
          className="
            mt-5
            rounded-[15px]
            border
            border-[#A66CFF]/15
            bg-[#6A0DAD]/10
            px-4
            py-3
            text-[14px]
            text-[#C9A4FF]
          "
        >
          Скоро будет доступно
        </div>
      </Card>
    </div>
  );
}