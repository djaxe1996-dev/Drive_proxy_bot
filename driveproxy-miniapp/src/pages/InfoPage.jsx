import {
  FileText,
  Info,
  MessageCircle,
  ShieldCheck,
} from "lucide-react";

import Card from "../components/Card";

const infoItems = [
  {
    icon: ShieldCheck,
    title: "Безопасность",
    text: "Используйте подписку только в личных целях и не передавайте ссылку третьим лицам.",
  },
  {
    icon: FileText,
    title: "Документы",
    text: "Политика конфиденциальности и правила сервиса будут доступны в этом разделе.",
  },
  {
    icon: MessageCircle,
    title: "Контакты",
    text: "По вопросам подключения и оплаты обращайтесь в поддержку.",
  },
];

export default function InfoPage() {
  return (
    <div className="space-y-4">
      <section className="pt-3">
        <p className="text-[14px] text-white/40">
          О сервисе
        </p>

        <h1 className="mt-1 text-[30px] font-bold">
          Информация
        </h1>
      </section>

      <Card className="p-5">
        <div className="flex h-12 w-12 items-center justify-center rounded-[16px] bg-cyan-400/10 text-cyan-200">
          <Info size={24} />
        </div>

        <h2 className="mt-4 text-[22px] font-semibold">
          DriveProxy Mini App
        </h2>

        <p className="mt-2 text-[14px] leading-6 text-white/45">
          Управляйте подпиской, устройствами и поддержкой из одного Telegram Mini App.
        </p>
      </Card>

      <div className="space-y-3">
        {infoItems.map((item) => {
          const Icon = item.icon;

          return (
            <Card key={item.title} className="p-4">
              <div className="flex items-start gap-3">
                <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-[13px] bg-violet-400/10 text-violet-200">
                  <Icon size={19} />
                </div>

                <div>
                  <div className="text-[15px] font-semibold">
                    {item.title}
                  </div>

                  <p className="mt-1 text-[12px] leading-5 text-white/42">
                    {item.text}
                  </p>
                </div>
              </div>
            </Card>
          );
        })}
      </div>
    </div>
  );
}
