"""İnternetten veri indiren katman (yalnız veri hazırlık aşamasında çalışır).

Her modül bir kaynağı indirir, `data/raw/` altına dondurur ve manifest yazar.
Araçlar (tools) ve harness bu paketi ASLA import etmez; çevrimdışı okuma
için bist.datastore kullanılır.
"""
