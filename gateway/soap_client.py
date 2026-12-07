
import os
import httpx
import xml.etree.ElementTree as ET

from defusedxml import ElementTree as SafeET
from defusedxml.common import DefusedXmlException
from fastapi import HTTPException

SOAP_URL = os.getenv(
    "SOAP_BACKEND_URL",
    "http://127.0.0.1:8001/soap"
)

SOAP_NS = "http://schemas.xmlsoap.org/soap/envelope/"
CITIZEN_NS = "urn:citizen-records"


async def fetch_citizen_record(record_id: str):

    # Build the SOAP XML request.
    envelope = ET.Element(f"{{{SOAP_NS}}}Envelope")
    body = ET.SubElement(envelope, f"{{{SOAP_NS}}}Body")

    operation = ET.SubElement(
        body, f"{{{CITIZEN_NS}}}GetCitizenRecord"
    )

    ET.SubElement(
        operation, f"{{{CITIZEN_NS}}}RecordId"
    ).text = record_id

    xml_request = ET.tostring(envelope, encoding="utf-8")

    # Send the request to the legacy system.
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(
                SOAP_URL,
                content=xml_request,
                headers={"Content-Type": "text/xml"}
            )

    except httpx.TimeoutException:
        raise HTTPException(
            status_code=504,
            detail="Legacy system timeout"
        )

    except httpx.RequestError:
        raise HTTPException(
            status_code=502,
            detail="Legacy system unavailable"
        )

    # Safely parse the SOAP response.
    try:
        root = SafeET.fromstring(response.content)
    except (ET.ParseError, DefusedXmlException):
        raise HTTPException(
            status_code=502,
            detail="Invalid SOAP response"
        )

    fault = root.find(
        f"./{{{SOAP_NS}}}Body/{{{SOAP_NS}}}Fault"
    )

    if fault is not None:
        if fault.findtext("faultstring") == "Record not found":
            raise HTTPException(
                status_code=404,
                detail="Record not found"
            )

        raise HTTPException(
            status_code=502,
            detail="Legacy system error"
        )

    if response.status_code != 200:
        raise HTTPException(
            status_code=502,
            detail="Legacy system error"
        )

    result = root.find(
        f"./{{{SOAP_NS}}}Body/"
        f"{{{CITIZEN_NS}}}GetCitizenRecordResponse"
    )

    if result is None:
        raise HTTPException(
            status_code=502,
            detail="Invalid legacy response"
        )

    returned_id = result.findtext(f"{{{CITIZEN_NS}}}RecordId")
    status = result.findtext(f"{{{CITIZEN_NS}}}Status")

    if returned_id != record_id or status not in {"Active", "Inactive"}:
        raise HTTPException(
            status_code=502,
            detail="Invalid record data"
        )

    # Convert the SOAP response into JSON-compatible data.
    return {
        "record_id": returned_id,
        "status": status
    }
