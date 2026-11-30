import AuthLayout from "@/components/AuthLayout";

export default function LayoutLoginAdmin({ children }: { children: React.ReactNode }) {
  return (
    <AuthLayout
      titulo="Gerencie pesquisas, links e usuários"
      texto="Acesso restrito a administradores: criar e publicar pesquisas, gerar links e consultar a auditoria."
    >
      {children}
    </AuthLayout>
  );
}
