from database import get_connection

conn = get_connection()
cur = conn.cursor()
cur.execute("UPDATE hospitals SET address='123 Healthcare Ave, Central Medical District', phone='+91-9876543210' WHERE address='' OR address IS NULL")
conn.commit()
print("Mock Addresses Applied!")
cur.close()
conn.close()
