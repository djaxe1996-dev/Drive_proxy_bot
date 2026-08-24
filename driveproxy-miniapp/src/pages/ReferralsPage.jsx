import {
  Copy,
  Gift,
  Users,
} from "lucide-react";

import Card from "../components/Card";

export default function ReferralsPage() {
  return (
    <div className="space-y-4">
      <section className="pt-3">
        <p className="text-[14px] text-white/40">
          Приглашения и бонусы
        </p>

        <h1 className="mt-1 text-[30px] font-bold">
          Рефералы
        </h1>
      </section>

      <Card className="p-5">
        <div className="flex items-center justify-between gap-4">
          <div>
            <p className="text-[13px] text-white/42">
              Приглашено друзей
            </p>

            <h2 className="mt-2 text-[34px] font-bold">
              0
            </h2>
          </div>

          <div className="flex h-12 w-12 items-center justify-center rounded-[16px] bg-violet-400/10 text-violet-200">
            <Users size={24} />
          </div>
        </div>

        <div className="mt-5 rounded-[16px] bg-white/[0.045] p-4">
          <div className="flex items-center gap-2 text-[14px] font-semibold">
            <Gift size={18} className="text-cyan-200" />
            Бонус за приглашение
          </div>

          <p className="mt-2 text-[13px] leading-5 text-white/45">
            После подключения друга бонус будет зачислен на баланс.
          </p>
        </div>

        <button
          type="button"
          disabled
          className="
            mt-4
            flex
            w-full
            cursor-not-allowed
            items-center
            justify-center
            gap-2
            rounded-[15px]
            bg-violet-300/30
            py-3
            text-[14px]
            font-semibold
            text-white/38
          "
        >
          <Copy size={17} />
          Скопировать ссылку
        </button>
      </Card>
    </div>
  );
}
