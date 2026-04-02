import psycopg2
from psycopg2 import OperationalError
from datetime import datetime

def create_connection(db_name, db_user, db_password, db_host="127.0.0.1", db_port="5432"):
    """
    Creates a connection to a PostgreSQL database.
    """
    connection = None
    try:
        connection = psycopg2.connect(
            database=db_name,
            user=db_user,
            password=db_password,
            host=db_host,
            port=db_port,
        )
        print(f"Connection to PostgreSQL DB '{db_name}' successful")
    except OperationalError as e:
        print(f"The error '{e}' occurred")
        
    return connection

def create_table(connection):
    """
    Creates the table with the required schema. We use `id` as the index.
    """
    create_table_query = """
    CREATE TABLE IF NOT EXISTS crawler_data (
        id SERIAL PRIMARY KEY,
        url TEXT NOT NULL,
        criticality INT,
        timestamp TIMESTAMP,
        file_data TEXT
    );
    """
    try:
        cursor = connection.cursor()
        cursor.execute(create_table_query)
        connection.commit()
        print("Table 'crawler_data' created successfully (or already exists).")
    except Exception as e:
        print(f"The error '{e}' occurred while creating the table.")
        connection.rollback()

def insert_data(connection, url, criticality, file_data, timestamp=None):
    """
    Inserts a new record into the crawler_data table.
    """
    if timestamp is None:
        timestamp = datetime.now()
        
    insert_query = """
    INSERT INTO crawler_data (url, criticality, timestamp, file_data)
    VALUES (%s, %s, %s, %s)
    RETURNING id;
    """
    try:
        cursor = connection.cursor()
        cursor.execute(insert_query, (url, criticality, timestamp, file_data))
        inserted_id = cursor.fetchone()[0]
        connection.commit()
        print(f"Data inserted successfully with ID: {inserted_id}")
        return inserted_id
    except Exception as e:
        print(f"The error '{e}' occurred while inserting data.")
        connection.rollback()
        return None

def update_criticality(connection, file_data, new_criticality):
    """
    Updates the criticality of an existing record matched by its file_data (path).
    """
    update_query = """
    UPDATE crawler_data
    SET criticality = %s
    WHERE file_data = %s;
    """
    try:
        cursor = connection.cursor()
        cursor.execute(update_query, (new_criticality, file_data))
        connection.commit()
        if cursor.rowcount > 0:
            print(f"Successfully updated criticality for {file_data} to {new_criticality}.")
        else:
            print(f"No matching record found for {file_data} to update.")
    except Exception as e:
        print(f"The error '{e}' occurred while updating criticality.")
        connection.rollback()

def query_data(connection):
    """
    Queries everything from the crawler_data table.
    Returns a list of dictionaries for easier JSON serialization.
    """
    select_query = "SELECT id, url, criticality, timestamp, file_data FROM crawler_data;"
    try:
        cursor = connection.cursor()
        cursor.execute(select_query)
        records = cursor.fetchall()
        
        results = []
        print("\n--- Fetched Records ---")
        for row in records:
            record_dict = {
                "id": row[0],
                "url": row[1],
                "criticality": row[2],
                "timestamp": row[3].isoformat() if row[3] else None,
                "file_data": row[4]
            }
            results.append(record_dict)
            print(f"Index(ID): {row[0]}, URL: {row[1]}, Criticality: {row[2]}, Timestamp: {row[3]}")
            file_preview = row[4][:60] + "..." if row[4] and len(row[4]) > 60 else row[4]
            print(f"   File Data: {file_preview}\n")
            
        return results
    except Exception as e:
        print(f"The error '{e}' occurred while querying data.")
        return []

'''if __name__ == "__main__":
    # Example usage: Replace with your actual database credentials
    db_name = "your_db"
    db_user = "your_user"
    db_password = "your_password"
    db_host = "127.0.0.1"
    db_port = "5432"

    conn = create_connection(db_name, db_user, db_password, db_host, db_port)
    
    if conn and not conn.closed:
        # 1. Create the table
        create_table(conn)
        
        # 2. Insert some data
        insert_data(
            connection=conn, 
            url="https://example.com/malicious-script.php", 
            criticality=5, 
            file_data="<?php echo 'test'; ?>", 
            timestamp=datetime.now()
        )
        insert_data(
            connection=conn, 
            url="https://example.com/about-us", 
            criticality=1, 
            file_data="<html><body>About us text.</body></html>",
            timestamp=datetime.now()
        )
        
        # 3. Query the data from Database
        query_data(conn)
        
        # Always remember to close connection when you are done!
        conn.close()
        print("Connection closed.")'''
