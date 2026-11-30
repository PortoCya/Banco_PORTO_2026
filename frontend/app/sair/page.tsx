"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { encerrarSessao } from "@/lib/api";

// "Sair" do painel cai aqui: apaga a sessão do site e do painel e volta ao início
export default function Sair() {
  const router = useRouter();

  useEffect(() => {
    encerrarSessao();
    router.replace("/");
  }, [router]);

  return (
    <div className="carregando" role="status" aria-live="polite">
      <span className="carregando-spinner" aria-hidden />
      <p>Saindo...</p>
    </div>
  );
}
