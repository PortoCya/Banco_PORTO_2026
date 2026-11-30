import AuthLayout from "@/components/AuthLayout";

export default function LayoutLogin({ children }: { children: React.ReactNode }) {
  return (
    <AuthLayout
      titulo="Acompanhe o NPS dos seus clientes"
      texto="Entre para ver as respostas, o NPS do período e os temas mais citados nos comentários."
    >
      {children}
    </AuthLayout>
  );
}
