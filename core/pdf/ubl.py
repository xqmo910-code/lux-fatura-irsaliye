"""GİB UBL 2.1 Invoice XML üretimi (satır bazlı KDV Percent alanı ile).

Namespace'ler UBL 2.1 standardına göredir; tüm kullanıcı verisi XML'e
güvenli şekilde kaçırılır. Percent alanı nokta ondalıkla yazılır (GİB şeması).
"""
import uuid
from datetime import datetime

from core.kdv import etkin_oran, hesapla

NS_INVOICE = "urn:oasis:names:tc:ubl:schema:xsd:Invoice-2"
NS_CAC = "urn:oasis:names:tc:ubl:CommonAggregateComponents-2"
NS_CBC = "urn:oasis:names:tc:ubl:CommonBasicComponents-2"


def _kacir(metin):
    """XML metni kaçışı: & < > \" ' → entity. Enjeksiyonu engeller."""
    s = str(metin if metin is not None else "")
    _amp = chr(38)  # &
    return (s.replace(_amp, _amp + "amp;").replace("<", _amp + "lt;").replace(">", _amp + "gt;")
             .replace(chr(34), _amp + "quot;").replace(chr(39), _amp + "apos;"))

def _sayi(deger):
    """Sayı alanları için nokta ondalıklı biçim (GİB şeması uyumlu)."""
    try:
        return f"{float(deger):.2f}"
    except (TypeError, ValueError):
        return "0.00"


def _yuzde(deger):
    """Percent alanı: nokta ondalıklı (örn. 18.5)."""
    try:
        v = float(deger)
    except (TypeError, ValueError):
        v = 0.0
    return str(int(v)) if v == int(v) else f"{v}"


def uret_ubl(siparis, firma, xml_yolu, belge_no=None, oran=None, net=None, kdv=None, genel=None):
    """UBL 2.1 Invoice XML yazar. Dönüş: xml_yolu (str)."""
    from pathlib import Path
    xml_yolu = Path(xml_yolu)
    xml_yolu.parent.mkdir(parents=True, exist_ok=True)
    adet = int(siparis.get("adet") or 0)
    try:
        birim = float(siparis.get("birim_fiyat") or 0)
    except (TypeError, ValueError):
        birim = 0.0
    tutar = adet * birim
    if oran is None:
        from core import db
        oran = etkin_oran(siparis, db.get_ayar("sabit_kdv", ""))
    if net is None or kdv is None or genel is None:
        net, kdv = hesapla(tutar, oran)
        genel = tutar
    net_s, kdv_s, genel_s = _sayi(net), _sayi(kdv), _sayi(genel)
    oran_yazi = _yuzde(oran)
    simdi = datetime.now()
    tarih = simdi.strftime("%Y-%m-%d")
    saat = simdi.strftime("%H:%M:%S")
    uid = str(uuid.uuid4())
    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<Invoice xmlns="{NS_INVOICE}"
         xmlns:cac="{NS_CAC}"
         xmlns:cbc="{NS_CBC}">
  <cbc:UBLVersionID>2.1</cbc:UBLVersionID>
  <cbc:CustomizationID>TR1.2</cbc:CustomizationID>
  <cbc:ProfileID>TR-EARSIV</cbc:ProfileID>
  <cbc:ID>{_kacir(belge_no or siparis.get('siparis_no', ''))}</cbc:ID>
  <cbc:UUID>{uid}</cbc:UUID>
  <cbc:IssueDate>{tarih}</cbc:IssueDate>
  <cbc:IssueTime>{saat}</cbc:IssueTime>
  <cbc:InvoiceTypeCode>ERS</cbc:InvoiceTypeCode>
  <cbc:DocumentCurrencyCode>TRY</cbc:DocumentCurrencyCode>
  <cac:AccountingSupplierParty>
    <cac:Party>
      <cac:PartyIdentification>
        <cbc:ID schemeID="VKN">{_kacir(firma.get('vergi_no', ''))}</cbc:ID>
      </cac:PartyIdentification>
      <cac:PartyName><cbc:Name>{_kacir(firma.get('unvan', ''))}</cbc:Name></cac:PartyName>
      <cac:PostalAddress>
        <cbc:StreetName>{_kacir(firma.get('adres', ''))}</cbc:StreetName>
      </cac:PostalAddress>
      <cac:PartyTaxScheme>
        <cbc:TaxID schemeID="VKN">{_kacir(firma.get('vergi_no', ''))}</cbc:TaxID>
        <cac:TaxScheme><cbc:ID>KDV</cbc:ID><cbc:Name>KDV</cbc:Name></cac:TaxScheme>
      </cac:PartyTaxScheme>
    </cac:Party>
  </cac:AccountingSupplierParty>
  <cac:AccountingCustomerParty>
    <cac:Party>
      <cac:PartyIdentification>
        <cbc:ID schemeID="VKN">{_kacir(siparis.get('vergi_no', ''))}</cbc:ID>
      </cac:PartyIdentification>
      <cac:PartyName><cbc:Name>{_kacir(siparis.get('musteri_ad', ''))}</cbc:Name></cac:PartyName>
      <cac:PostalAddress>
        <cbc:StreetName>{_kacir(siparis.get('musteri_adres', ''))}</cbc:StreetName>
      </cac:PostalAddress>
    </cac:Party>
  </cac:AccountingCustomerParty>
  <cac:TaxTotal>
    <cbc:TaxAmount currencyID="TRY">{kdv_s}</cbc:TaxAmount>
    <cac:TaxSubtotal>
      <cbc:TaxableAmount currencyID="TRY">{net_s}</cbc:TaxableAmount>
      <cbc:TaxAmount currencyID="TRY">{kdv_s}</cbc:TaxAmount>
      <cac:TaxCategory>
        <cbc:Percent>{oran_yazi}</cbc:Percent>
        <cac:TaxScheme><cbc:ID>KDV</cbc:ID><cbc:Name>KDV</cbc:Name></cac:TaxScheme>
      </cac:TaxCategory>
    </cac:TaxSubtotal>
  </cac:TaxTotal>
  <cac:LegalMonetaryTotal>
    <cbc:LineExtensionAmount currencyID="TRY">{net_s}</cbc:LineExtensionAmount>
    <cbc:TaxExclusiveAmount currencyID="TRY">{net_s}</cbc:TaxExclusiveAmount>
    <cbc:TaxInclusiveAmount currencyID="TRY">{genel_s}</cbc:TaxInclusiveAmount>
    <cbc:PayableAmount currencyID="TRY">{genel_s}</cbc:PayableAmount>
  </cac:LegalMonetaryTotal>
  <cac:InvoiceLine>
    <cbc:ID>1</cbc:ID>
    <cbc:InvoicedQuantity unitCode="NIU">{adet}</cbc:InvoicedQuantity>
    <cbc:LineExtensionAmount currencyID="TRY">{net_s}</cbc:LineExtensionAmount>
    <cac:TaxTotal>
      <cbc:TaxAmount currencyID="TRY">{kdv_s}</cbc:TaxAmount>
      <cac:TaxSubtotal>
        <cbc:TaxableAmount currencyID="TRY">{net_s}</cbc:TaxableAmount>
        <cbc:TaxAmount currencyID="TRY">{kdv_s}</cbc:TaxAmount>
        <cac:TaxCategory>
          <cbc:Percent>{oran_yazi}</cbc:Percent>
          <cac:TaxScheme><cbc:ID>KDV</cbc:ID><cbc:Name>KDV</cbc:Name></cac:TaxScheme>
        </cac:TaxCategory>
      </cac:TaxSubtotal>
    </cac:TaxTotal>
    <cac:Item>
      <cbc:Name>{_kacir(siparis.get('urun_adi', ''))}</cbc:Name>
    </cac:Item>
    <cac:Price>
      <cbc:PriceAmount currencyID="TRY">{_sayi(birim)}</cbc:PriceAmount>
      <cbc:BaseQuantity unitCode="NIU">{adet}</cbc:BaseQuantity>
    </cac:Price>
  </cac:InvoiceLine>
</Invoice>
"""
    xml_yolu.write_text(xml, encoding="utf-8")
    return str(xml_yolu)
