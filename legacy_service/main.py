
import asyncio
import xml.etree.ElementTree as ET

from defusedxml import ElementTree as SafeET
from defusedxml.common import DefusedXmlException
from fastapi import FastAPI, Request, Response

app = FastAPI(title="Legacy SOAP Service")

SOAP_NS = "http://schemas.xmlsoap.org/soap/envelope/"
CITIZEN_NS = "urn:citizen-records"

ET.register_namespace("soap", SOAP_NS)
ET.register_namespace("cit", CITIZEN_NS)

# Synthetic records for demonstration only.
RECORDS = {
    "record-101": {"status": "Active"},
    "record-102": {"status": "Inactive"}
}


def create_envelope():
    envelope = ET.Element(f"{{{SOAP_NS}}}Envelope")
    body = ET.SubElement(envelope, f"{{{SOAP_NS}}}Body")
    return envelope, body


def soap_response(envelope, status_code=200):
    return Response(
        content=ET.tostring(envelope, encoding="utf-8"),
        media_type="text/xml",
        status_code=status_code
    )


def soap_fault(code, message):
    envelope, body = create_envelope()
    fault = ET.SubElement(body, f"{{{SOAP_NS}}}Fault")

    ET.SubElement(fault, "faultcode").text = code
    ET.SubElement(fault, "faultstring").text = message

    return soap_response(envelope, 500)


@app.get("/health")
def health_check():
    return {"status": "healthy", "service": "Legacy SOAP"}


@app.post("/soap")
async def get_citizen_record(request: Request):
    try:
        root = SafeET.fromstring(await request.body())

        record_id = root.findtext(
            f"./{{{SOAP_NS}}}Body/"
            f"{{{CITIZEN_NS}}}GetCitizenRecord/"
            f"{{{CITIZEN_NS}}}RecordId"
        )

    except (ET.ParseError, DefusedXmlException):
        return soap_fault("soap:Client", "Invalid XML")

    if not record_id:
        return soap_fault("soap:Client", "Record ID is required")

    # Simulate legacy system latency.
    await asyncio.sleep(3)

    if record_id not in RECORDS:
        return soap_fault("soap:Client", "Record not found")

    envelope, body = create_envelope()

    result = ET.SubElement(
        body, f"{{{CITIZEN_NS}}}GetCitizenRecordResponse"
    )

    ET.SubElement(
        result, f"{{{CITIZEN_NS}}}RecordId"
    ).text = record_id

    ET.SubElement(
        result, f"{{{CITIZEN_NS}}}Status"
    ).text = RECORDS[record_id]["status"]

    return soap_response(envelope)
