"""Generate the fictional sample PDFs used by the RAG demo and its eval.

uv run python -m rag.data.make_samples
"""
from pathlib import Path

from fpdf import FPDF

OUT = Path(__file__).parent / "docs"

HANDBOOK = ("manual_empleados_andes_outdoor.pdf", "Manual del empleado - Andes Outdoor S.A.S.", [
    ("1. Vacaciones y permisos", [
        "Todo empleado con contrato a término indefinido tiene derecho a 15 días hábiles de vacaciones "
        "remuneradas por cada año de servicio. Las vacaciones deben solicitarse en la plataforma de talento "
        "humano con al menos 20 días calendario de anticipación y requieren aprobación del jefe inmediato.",
        "Se pueden acumular como máximo dos periodos de vacaciones. A partir del tercer periodo pendiente, "
        "talento humano programará las vacaciones de forma obligatoria.",
        "Permiso por calamidad doméstica: hasta 3 días hábiles remunerados por evento, presentando soporte "
        "dentro de los 5 días siguientes al regreso. Licencia de paternidad: 2 semanas, según la ley vigente.",
    ]),
    ("2. Trabajo remoto", [
        "El modelo de trabajo es híbrido: los equipos de tecnología y finanzas pueden trabajar en remoto hasta "
        "3 días por semana. Los equipos de tienda y bodega trabajan presencialmente.",
        "Los martes son día de oficina obligatorio para todos los equipos híbridos, para las reuniones de "
        "planeación semanal en la sede de Bogotá (Calle 93 #11-20).",
        "La empresa reconoce un auxilio de conectividad de 120.000 COP mensuales a quienes trabajen en "
        "remoto al menos 2 días por semana. El auxilio se paga en la nómina de fin de mes.",
    ]),
    ("3. Gastos de viaje", [
        "Los viajes de trabajo deben aprobarse por el director del área antes de comprar tiquetes. Los "
        "tiquetes aéreos se compran en clase económica a través de la agencia corporativa.",
        "Viáticos diarios: 180.000 COP en ciudades capitales y 130.000 COP en otros municipios, para "
        "alimentación y transporte local. El hospedaje se paga directamente por la agencia.",
        "Las facturas deben legalizarse en un plazo máximo de 10 días hábiles después de terminado el viaje. "
        "Gastos sin factura electrónica a nombre de la empresa no son reembolsables. Las bebidas alcohólicas "
        "no son reembolsables en ningún caso.",
    ]),
    ("4. Equipos y seguridad de la información", [
        "Cada empleado recibe un portátil corporativo. Está prohibido instalar software sin licencia o "
        "desactivar el antivirus. La pérdida o robo del equipo debe reportarse a mesa de ayuda en menos de "
        "24 horas, escribiendo a soporte@andesoutdoor.example.",
        "Las contraseñas deben tener al menos 12 caracteres y se cambian cada 90 días. Es obligatorio activar "
        "el segundo factor de autenticación en el correo corporativo.",
        "Nunca se deben compartir datos personales de clientes por WhatsApp o correo personal. Los incidentes "
        "de seguridad se reportan al oficial de seguridad en la extensión 4410.",
    ]),
    ("5. Evaluación de desempeño y bonificaciones", [
        "La evaluación de desempeño se realiza dos veces al año, en junio y diciembre. Combina objetivos "
        "individuales (60%) y competencias (40%).",
        "La bonificación anual equivale hasta a un salario mensual y se paga en marzo, solo si la empresa "
        "cumple al menos el 90% de la meta de EBITDA y el empleado obtiene una calificación mínima de 3,5 "
        "sobre 5.",
    ]),
])

POLICY = ("andes_outdoor_returns_and_warranty.pdf", "Andes Outdoor - Returns, Warranty & Shipping Policy", [
    ("1. Returns", [
        "Online purchases can be returned within 30 calendar days of delivery for a full refund, as long as "
        "the product is unused, with its original tags and packaging. Store purchases can be returned within "
        "15 days with the receipt.",
        "Final-sale items (marked in red on the website), personalized products and opened sleeping-bag liners "
        "cannot be returned for hygiene reasons.",
        "Refunds are issued to the original payment method within 5 business days after the warehouse "
        "inspects the item. Return shipping is free for customers in Colombia using the prepaid label.",
    ]),
    ("2. Warranty", [
        "Tents, backpacks and footwear have a 2-year warranty against manufacturing defects. Electronics such "
        "as headlamps and GPS units have a 1-year warranty. Normal wear and tear, misuse and damage from "
        "improper washing are not covered.",
        "To file a warranty claim, email warranty@andesoutdoor.example with the order number and photos of the "
        "defect. The team answers within 3 business days and may repair, replace or refund the product.",
    ]),
    ("3. Shipping", [
        "Standard shipping inside Colombia takes 2 to 5 business days and is free for orders over 250,000 COP; "
        "otherwise it costs 15,000 COP. Express shipping (24-48 hours) is available in Bogota, Medellin and "
        "Cali for 28,000 COP.",
        "International shipping is not available at this time. Orders placed after 2 p.m. or on weekends are "
        "dispatched the next business day.",
    ]),
])


def make(name: str, title: str, sections: list) -> None:
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=20)
    for i, (heading, paragraphs) in enumerate(sections):
        pdf.add_page()  # one section per page -> page citations are meaningful
        if i == 0:
            pdf.set_font("Helvetica", "B", 16)
            pdf.multi_cell(0, 9, title)
            pdf.ln(4)
        pdf.set_font("Helvetica", "B", 13)
        pdf.multi_cell(0, 8, heading)
        pdf.ln(2)
        pdf.set_font("Helvetica", size=11)
        for p in paragraphs:
            pdf.multi_cell(0, 6, p)
            pdf.ln(3)
    pdf.output(OUT / name)
    print("wrote", OUT / name)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    make(*HANDBOOK)
    make(*POLICY)
