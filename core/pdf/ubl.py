"""GİB UBL 2.1 Invoice XML üretimi (satır bazlı KDV Percent alanı ile)."""
from datetime import datetime

from core.kdv import etkin_oran, hesapla


def _etiket(metin):
    return str(metin or "").replace("&", "&").replace("<", "<").replace(">", ">")


def uret_ubl(siparis, firma, xml_yolu, belge_no=None, oran=None, net=None, kdv=None, genel=None):
    """UBL 2.1 Invoice XML yazar. Dönüş: xml_yolu (str)."""
    from pathlib import Path
    xml_yolu = Path(xml_yolu)
    xml_yolu.parent.mkdir(parents=True, exist_ok=True)
    adet = int(siparis.get("adet") or 0)
    birim = float(siparis.get("birim_fiyat") or 0)
    tutar = adet * birim
    if oran is None:
        from core import db
        oran = etkin_oran(siparis, db.get_ayar("sabit_kdv", ""))
    if net is None or kdv is None or genel is None:
        net, kdv = hesapla(tutar, oran)
        genel = tutar
    oran_yazi = str(int(oran)) if float(oran).is_integer() else str(oran).replace(".", ",")
    tarih = datetime.now().strftime("%Y-%m-%d")
    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<Invoice xmlns="urn:oasis:names:tc:ubl:XML:2.1"
         xmlns:cac="urn:oasis:names:tc:ubl:Schema#XSD:CommonAggregateComponents:2"
         xmlns:cbc="urn:oasis:names:tc:ubl:Schema#XSD:CommonBasicComponents:2">
  <cbc:UBLVersionID>2.1</cbc:UBLVersionID>
  <cbc:CustomizationID>TR1.2</cbc:CustomizationID>
  <cbc:ProfileID>TR-EARSIV</cbc:ProfileID>
  <cbc:ID>{_etiket(belge_no or siparis.get('siparis_no', ''))}</cbc:ID>
  <cbc:IssueDate>{tarih}</cbc:IssueDate>
  <cbc:InvoiceTypeCode>ERS</cbc:InvoiceTypeCode>
  <cac:AccountingSupplierParty>
    <cac:Party>
      <cac:PartyIdentification>
        <cbc:ID schemeID="VKN">{_etiket(firma.get('vergi_no', ''))}</cbc:ID>
        <cbc:SchemeName>Vergi Kimlik Numarası</cbc:SchemeName>
      </cac:PartyIdentification>
      <cac:PartyName><cbc:Name>{_etiket(firma.get('unvan', ''))}</cbc:Name></cac:PartyName>
      <cac:PostalAddress>
        <cbc:StreetName>{_etiket(firma.get('adres', ''))}</cbc:StreetName>
      </cac:PostalAddress>
      <cac:PartyTaxScheme>
        <cbc:TaxID schemeID="VKN">{_etiket(firma.get('vergi_no', ''))}</cbc:TaxID>
        <cac:TaxScheme><cbc:ID>KDV</cbc:ID><cbc:Name>KDV</cbc:Name></cac:TaxScheme>
      </cac:PartyTaxScheme>
    </cac:Party>
  </cac:AccountingSupplierParty>
  <cac:AccountingCustomerParty>
    <cac:Party>
      <cac:PartyIdentification>
        <cbc:ID schemeID="VKN">{_etiket(siparis.get('vergi_no', ''))}</cbc:ID>
        <cbc:SchemeName>Vergi Kimlik Numarası</cbc:SchemeName>
      </cac:PartyIdentification>
      <cac:PartyName><cbc:Name>{_etiket(siparis.get('musteri_ad', ''))}</cbc:Name></cac:PartyName>
      <cac:PostalAddress>
        <cbc:StreetName>{_etiket(siparis.get('musteri_adres', ''))}</cbc:StreetName>
      </cac:PostalAddress>
    </cac:Party>
  </cac:AccountingCustomerParty>
  <cac:TaxTotal>
    <cbc:TaxAmount currencyID="TRY">{kdv:.2f}</cbc:TaxAmount>
    <cac:TaxSubtotal>
      <cbc:TaxableAmount currencyID="TRY">{net:.2f}</cbc:TaxableAmount>
      <cbc:TaxAmount currencyID="TRY">{kdv:.2f}</cbc:TaxAmount>
      <cac:TaxCategory>
        <cbc:ID>201</cbc:ID>
        <cbc:Name>KDV</cbc:Name>
        <cbc:Percent>{oran_yazi}</cbc:Percent>
      </cac:TaxCategory>
    </cac:TaxSubtotal>
  </cac:TaxTotal>
  <cac:LegalMonetaryTotal>
    <cbc:LineExtensionAmount currencyID="TRY">{net:.2f}</cbc:LineExtensionAmount>
    <cbc:TaxExclusiveAmount currencyID="TRY">{net:.2f}</cbc:TaxExclusiveAmount>
    <cbc:TaxInclusiveAmount currencyID="TRY">{genel:.2f}</cbc:TaxInclusiveAmount>
    <cbc:PayableAmount currencyID="TRY">{genel:.2f}</cbc:PayableAmount>
  </cac:LegalMonetaryTotal>
  <cac:InvoiceLine>
    <cbc:ID>1</cbc:ID>
    <cbc:InvoicedQuantity unitCode="NIU">{adet}</cbc:InvoicedQuantity>
    <cbc:LineExtensionAmount currencyID="TRY">{net:.2f}</cbc:LineExtensionAmount>
    <cac:TaxTotal>
      <cbc:TaxAmount currencyID="TRY">{kdv:.2f}</cbc:TaxAmount>
      <cac:TaxSubtotal>
        <cbc:TaxableAmount currencyID="TRY">{net:.2f}</cbc:TaxableAmount>
        <cbc:TaxAmount currencyID="TRY">{kdv:.2f}</cbc:TaxAmount>
        <cac:TaxCategory>
          <cbc:ID>201</cbc:ID>
          <cbc:Name>KDV</cbc:Name>
          <cbc:Percent>{oran_yazi}</cbc:Percent>
        </cac:TaxCategory>
      </cac:TaxSubtotal>
    </cac:TaxTotal>
    <cac:Item>
      <cbc:Name>{_etiket(siparis.get('urun_adi', ''))}</cbc:Name>
    </cac:Item>
    <cac:Price>
      <cbc:PriceAmount currencyID="TRY">{birim:.2f}</cbc:PriceAmount>
      <cbc:BaseQuantity unitCode="NIU">{adet}</cbc:BaseQuantity>
    </cac:Price>
  </cac:InvoiceLine>
</Invoice>
"""
    xml_yolu.write_text(xml, encoding="utf-8")
    return str(xml_yolu)
