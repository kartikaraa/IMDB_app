from flask import Blueprint, render_template, redirect, url_for, request, flash, session
from connect import create_connection
from werkzeug.security import generate_password_hash, check_password_hash
import matplotlib.pyplot as plt
import io
import base64

# Create a blueprint for modular routing
routes = Blueprint('routes', __name__)

# Redirect the root URL to the home page
@routes.route('/')
def index():
    return redirect(url_for('routes.login'))

from flask import Blueprint, send_from_directory, current_app
import os

@routes.route('/favicon.ico')
def favicon():
    return send_from_directory(
        os.path.join(current_app.root_path, 'static'),
        'favicon.ico',
        mimetype='image/vnd.microsoft.icon'
    )

# Display the register
@routes.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']
        confirm_password = request.form['confirm_password']
        role = request.form['role']
        
        # Validate form inputs
        if not name or not email or not password:
            flash('Please fill in all fields.', 'danger')
        elif password != confirm_password:
            flash('Passwords do not match.', 'danger')
        else:
            # Create a database connection
            conn = create_connection()  # Assuming this function establishes a database connection
            
            if conn:
                try:
                    cursor = conn.cursor()
                    
                    # Hash the password (important for security)
                    hashed_password = generate_password_hash(password)
                    
                    # Insert the new user into the database
                    cursor.execute('''
                        INSERT INTO users (name, email, password, role)
                        VALUES (?, ?, ?, ?)
                    ''', (name, email, hashed_password, role))
                    
                    # Commit changes and close the connection
                    conn.commit()
                    cursor.close()
                    conn.close()
                    
                    flash('Registration successful! You can now log in.', 'success')
                    return redirect('/login')  # Redirect to login page
                except Exception as e:
                    # Handle cases like duplicate emails
                    flash(f'The email {email} is already registered.', 'danger')
                    conn.close()
            else:
                flash('Database connection failed.', 'danger')
    
    # Render the registration form
    return render_template('register.html')

@routes.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        
        # Create a connection to the database
        conn = create_connection()
        
        if conn:
            cursor = conn.cursor()
            
            # Query only the hashed password for the provided email
            cursor.execute('SELECT password, role FROM users WHERE email = ?', (email))
            user = cursor.fetchone()
            
            cursor.close()
            conn.close()
            
            if user:
                hashed_password = user[0]
                role = user[1]
                
                # Verify the hashed password
                if check_password_hash(hashed_password, password):
                    # Fill the session with the user's email
                    session['email'] = email
                    session['role'] = role
                    flash('Login successful!', 'success')
                    return redirect(url_for('routes.home'))
                else:
                    flash('Invalid email or password', 'danger')
            else:
                flash('Invalid email or password', 'danger')
        else:
            flash('Failed to connect to the database', 'danger')
        
    return render_template('login.html')

# Logout the user
@routes.route('/logout')
def logout():
    session.pop('email', None)
    flash('You have been logged out.', 'info')
    return redirect(url_for('routes.login'))

# Display the home page
@routes.route('/home')
def home():
    if 'email' in session:
        return render_template('home.html', role=session['role'])
    else:
        return redirect(url_for('routes.login'))

@routes.route('/user')
def user():
    try:
        conn = create_connection()
        if conn:
            cursor = conn.cursor()

            # Tutup koneksi
            cursor.close()
            conn.close()
            
        else:
            flash("Failed to connect to the database.", 'danger')
            return render_template('user.html')

    except Exception as e:
        print(f"Error: {e}")  # Log error ke terminal
        flash(f"Error: {str(e)}", 'danger')
        return render_template('user.html')

@routes.route('/eksekutif')
def eksekutif():
    try:
        conn = create_connection()
        if conn:
            cursor = conn.cursor()
            
            # 1. Daftar 5 Film Terbaik
            cursor.execute("""
                SELECT tb.primaryTitle, tb.startYear, tr.averageRating
                FROM shows s
                JOIN show_titles st ON s.show_id = st.show_id
                JOIN title_basics tb ON st.title_id = tb.tconst
                JOIN title_ratings tr ON tb.tconst = tr.tconst
                ORDER BY tr.averageRating DESC, tb.startYear DESC
                OFFSET 0 ROWS FETCH NEXT 5 ROWS ONLY;
            """)
            top_5_movies = cursor.fetchall()
            
            # 2. Daftar Show dengan Performa Terbaik
            cursor.execute("""
                SELECT st.title AS show_title, s.popularity, sv.vote_average, sv.vote_count
                FROM show_titles st
                JOIN shows s ON st.show_id = s.show_id
                JOIN show_votes sv ON s.show_id = sv.show_id
                ORDER BY s.popularity DESC, sv.vote_average DESC, sv.vote_count DESC
                OFFSET 0 ROWS FETCH NEXT 5 ROWS ONLY;
            """)
            top_5_shows = cursor.fetchall()
            
            # 3. Production Company dengan Popularitas Tinggi
            cursor.execute("""
                SELECT p.production_company_name AS ProductionCompany, s.name AS ShowName, s.popularity AS Popularity
                FROM production_companies pc
                JOIN production_company_types p ON pc.production_company_type_id = p.production_company_type_id
                JOIN shows s ON pc.show_id = s.show_id
                ORDER BY s.popularity DESC
                OFFSET 0 ROWS FETCH NEXT 10 ROWS ONLY;
            """)
            top_production_companies = cursor.fetchall()
            
            # 4. Analisis Tren Genre
            cursor.execute("""
                SELECT gt.genre_name AS Genre, ROUND(AVG(s.popularity),2) AS AvgPopularity, COUNT(s.show_id) AS TotalShows
                FROM genres g
                JOIN genre_types gt ON g.genre_type_id = gt.genre_type_id
                JOIN shows s ON g.show_id = s.show_id
                GROUP BY gt.genre_name
                ORDER BY AvgPopularity DESC;
            """)
            genre_trends = cursor.fetchall()
            
            # 5. Acara Berdasarkan Platform Distribusi
            cursor.execute("""
                SELECT nt.network_name AS Platform, COUNT(s.show_id) AS TotalShows, AVG(s.vote_average) AS AvgRating
                FROM networks n
                JOIN network_types nt ON n.network_type_id = nt.network_type_id
                JOIN show_votes s ON n.show_id = s.show_id
                GROUP BY nt.network_name
                ORDER BY TotalShows DESC, AvgRating DESC
                OFFSET 0 ROWS FETCH NEXT 10 ROWS ONLY;
            """)
            distribution_platforms = cursor.fetchall()
            
            # 7. Statistik Negara untuk Show
            cursor.execute("""
                SELECT oc.origin_country_name AS OriginCountry, COUNT(pc.show_id) AS TotalShows
                FROM production_countries pc
                JOIN origin_country_types oc ON pc.origin_country_type_id = oc.origin_country_type_id
                GROUP BY oc.origin_country_name
                ORDER BY TotalShows DESC
                OFFSET 0 ROWS FETCH NEXT 10 ROWS ONLY;
            """)
            country_stats = cursor.fetchall()
            
            # Tutup koneksi
            cursor.close()
            conn.close()
            
            # Kirim semua hasil ke template
            return render_template(
                'eksekutif.html',
                top_5_movies=top_5_movies,
                top_5_shows=top_5_shows,
                top_production_companies=top_production_companies,
                genre_trends=genre_trends,
                distribution_platforms=distribution_platforms,
                country_stats=country_stats
            )
        else:
            flash("Failed to connect to the database.", 'danger')
            return render_template('eksekutif.html')

    except Exception as e:
        print(f"Error: {e}")  # Log error ke terminal
        flash(f"Error: {str(e)}", 'danger')
        return render_template('eksekutif.html')

@routes.route('/produser')
def produser():
    try:
        conn = create_connection()
        if conn:
            cursor = conn.cursor()

            # 1. Grafik Popularitas Setiap Proyek
            cursor.execute("SELECT name, popularity FROM shows ORDER BY popularity DESC")
            popularity_data = cursor.fetchall()

            # Membuat Grafik Popularitas
            project_names = [item[0] for item in popularity_data]
            popularity_scores = [item[1] for item in popularity_data]
            plt.figure(figsize=(10, 6))
            plt.barh(project_names[:10], popularity_scores[:10], color='skyblue')
            plt.xlabel('Popularity')
            plt.title('Top 10 Most Popular Projects')
            plt.tight_layout()
            popularity_img = save_plot_to_base64()

            # 2. Grafik Durasi Episode vs Popularitas
            cursor.execute("SELECT name, episode_run_time, popularity FROM shows")
            episode_data = cursor.fetchall()

            # Membuat Grafik Durasi Episode vs Popularitas
            episode_names = [item[0] for item in episode_data]
            episode_durations = [item[1] for item in episode_data]
            episode_popularity = [item[2] for item in episode_data]
            plt.figure(figsize=(10, 6))
            plt.scatter(episode_durations, episode_popularity, color='orange')
            plt.xlabel('Episode Duration')
            plt.ylabel('Popularity')
            plt.title('Episode Duration vs Popularity')
            plt.tight_layout()
            duration_vs_popularity_img = save_plot_to_base64()

            # 3. Jumlah Film dan Acara TV Berdasarkan Tipe
            cursor.execute("SELECT titleType, COUNT(*) AS count FROM title_basics GROUP BY titleType")
            title_type_data = cursor.fetchall()

            # 4. Rating Rata-rata Berdasarkan Tipe
            cursor.execute("""
                SELECT tb.titleType, ROUND(AVG(tr.averageRating), 2) AS average_rating
                FROM title_basics tb
                JOIN title_ratings tr ON tb.tconst = tr.tconst
                GROUP BY tb.titleType
            """)
            rating_data = cursor.fetchall()

            # 6. Analisis Waktu Rilis (Bulan)
            cursor.execute("""
                SELECT 
                    SUBSTRING(a.date, 6, 2) AS release_month,
                    ROUND(AVG(sr.vote_average), 2) AS avg_rating, 
                    ROUND(AVG(s.popularity), 2) AS avg_popularity, 
                    COUNT(s.show_id) AS total_shows
                FROM air_dates a
                LEFT JOIN shows s ON a.show_id = s.show_id
                LEFT JOIN show_votes sr ON s.show_id = sr.show_id
                WHERE a.is_first = 1
                GROUP BY SUBSTRING(a.date, 6, 2)
                ORDER BY avg_popularity DESC, avg_rating DESC;
            """)
            release_month_data = cursor.fetchall()

            # 7. Rekomendasi Talkshow untuk Promosi Film
            cursor.execute("""
                SELECT 
                    s.show_id, 
                    s.name AS show_name, 
                    sr.vote_average AS average_rating, 
                    s.popularity
                FROM shows s
                LEFT JOIN genres g ON s.show_id = g.show_id
                LEFT JOIN show_votes sr ON s.show_id = sr.show_id
                WHERE sr.vote_average > 7.5 AND s.popularity > 300 
                AND (g.genre_type_id = '20' OR g.genre_type_id = '21' OR g.genre_type_id = '27')
                ORDER BY sr.vote_average DESC;
            """)
            talkshow_recommendations = cursor.fetchall()


            # Tutup cursor dan koneksi
            cursor.close()
            conn.close()

            return render_template('produser.html', 
                                   popularity_img=popularity_img, 
                                   duration_vs_popularity_img=duration_vs_popularity_img,
                                   title_type_data=title_type_data,
                                   rating_data=rating_data,
                                   release_month_data=release_month_data,
                                   talkshow_recommendations=talkshow_recommendations)

        else:
            flash("Failed to connect to the database.", 'danger')
            return render_template('produser.html')

    except Exception as e:
        print(f"Error: {e}")  # Log error ke terminal
        flash(f"Error: {str(e)}", 'danger')
        return render_template('produser.html')


def save_plot_to_base64():
    """Helper function to save the plot as a base64 string."""
    img = io.BytesIO()
    plt.savefig(img, format='png')
    img.seek(0)
    img_base64 = base64.b64encode(img.getvalue()).decode('utf-8')
    plt.close()  # Close the plot after saving
    return f"data:image/png;base64,{img_base64}"

@routes.route('/search', methods=['GET', 'POST'])
def search():
    if request.method == 'POST':
        title = request.form['title']  # Get the title from the form
        
        # Validate the input
        if not title:
            flash('Please enter a title to search.', 'danger')
            return render_template('search.html', results=None)
        
        try:
            conn = create_connection()
            if conn:
                cursor = conn.cursor()
                
                # Query to find matching titles
                query = """
                    SELECT 
                        sb.primaryTitle AS Title,
                        sb.startYear AS ReleaseYear,
                        CASE 
                            WHEN sb.titleType = 'movie' THEN 'Film'
                            WHEN sb.titleType = 'tvSeries' THEN 'TV Series'
                            ELSE sb.titleType 
                        END AS ContentType,
                        STRING_AGG(g.genre_name, ', ') AS Genres,
                        COALESCE(sr.vote_average, tr.averageRating) AS Rating
                    FROM title_basics sb
                    LEFT JOIN movie_genres mg ON sb.tconst = mg.tconst
                    LEFT JOIN genre_types g ON mg.genre_id = g.genre_type_id
                    LEFT JOIN show_titles st ON sb.tconst = st.title_id
                    LEFT JOIN shows s ON st.show_id = s.show_id
                    LEFT JOIN show_votes sr ON s.show_id = sr.show_id
                    LEFT JOIN title_ratings tr ON sb.tconst = tr.tconst
                    WHERE sb.primaryTitle LIKE ?
                    GROUP BY sb.primaryTitle, sb.startYear, sb.titleType, sr.vote_average, tr.averageRating
                    ORDER BY sb.primaryTitle
                """
                
                cursor.execute(query, ('%' + title + '%',))
                results = cursor.fetchall()
                
                cursor.close()
                conn.close()
                
                # Render the search results in the template
                return render_template('search.html', results=results)
            else:
                flash("Failed to connect to the database.", 'danger')
                return render_template('search.html', results=None)
        except Exception as e:
            print(f"Error: {e}")  # Log error to the terminal
            flash(f"An error occurred: {str(e)}", 'danger')
            return render_template('search.html', results=None)
    else:
        return render_template('search.html', results=None)


@routes.route('/production_companies')
def production_companies():
    if 'email' in session:
        # Get the current page number from the query string (default to page 1)
        page = request.args.get('page', 1, type=int)
        per_page = 50  # Number of items per page
        
        # Calculate the starting row for the query (offset)
        offset = (page - 1) * per_page
        
        # Get a connection to the database
        conn = create_connection()
        
        if conn:
            # Create a cursor from the connection
            cursor = conn.cursor()
            
            # Execute a query with pagination using OFFSET and FETCH NEXT
            cursor.execute('''
                SELECT show_id, production_company_type_id 
                FROM production_companies
                ORDER BY show_id  -- or any other column for sorting
                OFFSET ? ROWS
                FETCH NEXT ? ROWS ONLY
            ''', (offset, per_page))
            
            # Fetch the results
            prodcompany = cursor.fetchall()
            
            # Get the total count of rows to calculate the number of pages
            cursor.execute('SELECT COUNT(*) FROM production_companies')
            total_count = cursor.fetchone()[0]
            
            # Close the cursor and connection
            cursor.close()
            conn.close()

            # Calculate total number of pages
            total_pages = (total_count + per_page - 1) // per_page
            
            # Pass the results, total pages, and current page to the template
            return render_template('production_companies.html', prodcompany=prodcompany, total_pages=total_pages, current_page=page)
        else:
            return render_template('production_companies.html', prodcompany=None)
    else:
        return redirect(url_for('routes.login'))

# Create a new production company
@routes.route('/production_companies/create', methods=['GET', 'POST'])
def create_production_company():
    if 'email' in session:
        # Handle the form submission when the method is POST
        if request.method == 'POST':
            prod_show_id = request.form.get('show_id')
            prod_production_company_type_id = request.form.get('production_company_type_id')
            
            # Get a connection to the database
            conn = create_connection()
            
            # Check if the connection was successful
            if conn:
                cursor = conn.cursor()
                try:
                    # Insert the new production company into the database
                    cursor.execute('INSERT INTO production_companies (show_id, production_company_type_id) VALUES (?, ?)', (prod_show_id, prod_production_company_type_id))
                    conn.commit()  # Commit the transaction
                    
                    # Redirect to the production companies list with a success message
                    flash('Production Company added successfully!', 'success')
                    return redirect(url_for('routes.production_companies'))
                except Exception as e:
                    flash(f'Error: {str(e)}', 'danger')  # Flash error message
                finally:
                    cursor.close()
                    conn.close()
            
            flash('Failed to connect to the database', 'danger')  # Error if connection failed

        # Render the form for GET request
        return render_template('create_production_company.html')
    else:
        return redirect(url_for('routes.login'))

# Delete a production company
@routes.route('/production_companies/delete/<show_id>', methods=['POST'])
def delete_production_company(show_id):
    if 'email' in session:
        user_role = session.get('role')  # Ambil role dari session
        
        if user_role == 'eksekutif':  
            flash('You do not have permission to delete production companies.', 'danger')
            return redirect(url_for('routes.production_companies'))
        
        # Get a connection to the database
        conn = create_connection()
        
        if conn:
            cursor = conn.cursor()
            try:
                # Delete the production company from the database
                cursor.execute('DELETE FROM production_companies WHERE show_id = ?', (show_id,))
                conn.commit()  # Commit the transaction
                
                flash('Production Company deleted successfully!', 'success')
            except Exception as e:
                flash(f'Error: {str(e)}', 'danger')
            finally:
                cursor.close()
                conn.close()  # Ensure the connection is closed
        else:
            flash('Error: Unable to connect to the database.', 'danger')
        
        return redirect(url_for('routes.production_companies'))
    else:
        return redirect(url_for('routes.login'))

# Update a production company
@routes.route('/production_companies/update/<int:show_id>', methods=['GET', 'POST'])
def update_production_company(show_id):
    if 'email' in session:
        conn = create_connection()
        if conn:
            cursor = conn.cursor()
            try:
                # Handle the form submission when the method is POST
                if request.method == 'POST':
                    # Get updated data from the form
                    new_show_id = request.form['show_id']
                    production_company_type_id = request.form['production_company_type_id']

                    # Update the production company in the database
                    cursor.execute('UPDATE production_companies SET show_id = ?, production_company_type_id = ? WHERE show_id = ?', 
                                   (new_show_id, production_company_type_id, show_id))
                    conn.commit()

                    flash('Production Company updated successfully!', 'success')
                    return redirect(url_for('routes.production_companies'))

                # For GET request, fetch current data to pre-fill the form
                cursor.execute('SELECT show_id, production_company_type_id FROM production_companies WHERE show_id = ?', (show_id,))
                production_company = cursor.fetchone()
                
                if not production_company:
                    flash('Production Company not found!', 'danger')
                    return redirect(url_for('routes.production_companies'))

                # Pass both show_id and production_company_type_id to the form
                return render_template('update_production_company.html', production_company={'show_id': production_company[0], 'production_company_type_id': production_company[1]})

            except Exception as e:
                flash(f'Error: {str(e)}', 'danger')
                return redirect(url_for('routes.production_companies'))
            finally:
                cursor.close()
                conn.close()
        else:
            flash('Error: Unable to connect to the database.', 'danger')
            return redirect(url_for('routes.production_companies'))
    else:
        return redirect(url_for('routes.login'))

TABLES = {
    'production_company_types': ['production_company_type_id', 'production_company_name'],
    'production_countries': ['show_id', 'production_country_type_id'],
    'origin_country_types': ['origin_country_type_id', 'origin_country_name']
}

@routes.route('/<table_name>')
def view_table(table_name):
    if 'email' in session:


        # Get the current page number from the query string (default to page 1)
        page = request.args.get('page', 1, type=int)
        per_page = 50  # Number of items per page
        
        # Calculate the starting row for the query (offset)
        offset = (page - 1) * per_page
        
        # Get a connection to the database
        conn = create_connection()
        
        if conn:
            # Create a cursor from the connection
            cursor = conn.cursor()
            
            # Dynamically execute a query with pagination using OFFSET and FETCH NEXT
            cursor.execute(f'''
                SELECT * 
                FROM {table_name}
                ORDER BY 1  -- or any other column for sorting
                OFFSET ? ROWS
                FETCH NEXT ? ROWS ONLY
            ''', (offset, per_page))
            
            # Fetch the results
            rows = cursor.fetchall()
            
            # Convert rows to dictionaries (column names from cursor.description)
            columns = [column[0] for column in cursor.description]
            records = [dict(zip(columns, row)) for row in rows]
            
            # Get the total count of rows to calculate the number of pages
            cursor.execute(f'SELECT COUNT(*) FROM {table_name}')
            total_count = cursor.fetchone()[0]
            
            # Close the cursor and connection
            cursor.close()
            conn.close()

            # Calculate total number of pages
            total_pages = (total_count + per_page - 1) // per_page
            
            # Pass the results, total pages, current page, and table name to the template
            return render_template('view_table.html', records=records, total_pages=total_pages, current_page=page, table_name=table_name)
        else:
            return render_template('view_table.html', records=None)
    else:
        return redirect(url_for('routes.login'))

# Create a new record in a table
@routes.route('/<table_name>/create', methods=['GET', 'POST'])
def create_record(table_name):
    if 'email' in session:
        if session.get('role') not in ['eksekutif', 'produser']:
            flash('You do not have permission to create records.', 'danger')
            return redirect(url_for('routes.view_table', table_name=table_name))
        
        # Handle the form submission when the method is POST
        if request.method == 'POST':
            # Assuming you dynamically get the form data (e.g., show_id and type_id)
            form_data = request.form.to_dict()
            
            # Get a connection to the database
            conn = create_connection()
            
            if conn:
                cursor = conn.cursor()
                try:
                    # Prepare the column names and values dynamically
                    columns = ', '.join(form_data.keys())
                    values = ', '.join(['?'] * len(form_data))
                    
                    # Dynamically insert the new record into the table
                    cursor.execute(f'INSERT INTO {table_name} ({columns}) VALUES ({values})', tuple(form_data.values()))
                    conn.commit()  # Commit the transaction
                    
                    # Redirect to the table view list with a success message
                    flash(f'{table_name.capitalize()} added successfully!', 'success')
                    return redirect(url_for('routes.view_table', table_name=table_name))
                except Exception as e:
                    flash(f'Error: {str(e)}', 'danger')
                finally:
                    cursor.close()
                    conn.close()
            
            flash('Failed to connect to the database', 'danger')  # Error if connection failed

        # Render the form for GET request
        return render_template(f'create_{table_name}.html', table_name=table_name)
    else:
        return redirect(url_for('routes.login'))

# Delete a record from a table
@routes.route('/<table_name>/delete/<int:id>', methods=['POST'])
def delete_record(table_name, id):
    if 'email' in session:
        if session.get('role') != 'produser':
            flash('You do not have permission to delete records.', 'danger')
            return redirect(url_for('routes.view_table', table_name=table_name))
        
        # Get a connection to the database
        conn = create_connection()
        
        if conn:
            cursor = conn.cursor()
            try:
                # Dynamically delete a record from the table
                cursor.execute(f'DELETE FROM {table_name} WHERE id = ?', (id,))
                conn.commit()  # Commit the transaction
                
                flash(f'{table_name.capitalize()} deleted successfully!', 'success')
            except Exception as e:
                flash(f'Error: {str(e)}', 'danger')
            finally:
                cursor.close()
                conn.close()
        
        return redirect(url_for('routes.view_table', table_name=table_name))
    else:
        return redirect(url_for('routes.login'))

# Update a record in a table
@routes.route('/<table_name>/update/<int:id>', methods=['GET', 'POST'])
def update_record(table_name, id):
    if 'email' in session:
        if session.get('role') not in ['eksekutif', 'produser']:
            flash('You do not have permission to update records.', 'danger')
            return redirect(url_for('routes.view_table', table_name=table_name))
        
        conn = create_connection()
        if conn:
            cursor = conn.cursor()
            try:
                # Dapatkan nama primary key kolom
                cursor.execute(f"""
                    SELECT COLUMN_NAME 
                    FROM INFORMATION_SCHEMA.KEY_COLUMN_USAGE 
                    WHERE TABLE_NAME = ? AND CONSTRAINT_NAME LIKE '%PK%'
                """, (table_name,))
                primary_key = cursor.fetchone()
                
                if not primary_key:
                    flash('Primary key not found for the table.', 'danger')
                    return redirect(url_for('routes.view_table', table_name=table_name))
                
                primary_key = primary_key[0]  # Nama kolom primary key
                
                # Handle POST request untuk update record
                if request.method == 'POST':
                    form_data = request.form.to_dict()
                    if not form_data:
                        flash('No data provided to update.', 'warning')
                        return redirect(url_for('routes.update_record', table_name=table_name, id=id))
                    
                    columns = ', '.join([f"{key} = ?" for key in form_data.keys()])
                    values = list(form_data.values()) + [id]

                    # Update record dengan kolom primary key dinamis
                    cursor.execute(f'UPDATE {table_name} SET {columns} WHERE {primary_key} = ?', tuple(values))
                    conn.commit()

                    flash(f'{table_name.capitalize()} updated successfully!', 'success')
                    return redirect(url_for('routes.view_table', table_name=table_name))

                # Handle GET request untuk pre-fill form
                cursor.execute(f'SELECT * FROM {table_name} WHERE {primary_key} = ?', (id,))
                record = cursor.fetchone()
                if not record:
                    flash(f'{table_name.capitalize()} not found!', 'danger')
                    return redirect(url_for('routes.view_table', table_name=table_name))
                
                # Convert record ke dictionary
                columns = [column[0] for column in cursor.description]
                record_dict = dict(zip(columns, record))
                
                return render_template(f'update_{table_name}.html', record=record_dict, table_name=table_name)
            
            except Exception as e:
                flash(f'Error: {str(e)}', 'danger')
                return redirect(url_for('routes.view_table', table_name=table_name))
            
            finally:
                cursor.close()
                conn.close()
        
        else:
            flash('Error: Unable to connect to the database.', 'danger')
            return redirect(url_for('routes.view_table', table_name=table_name))
    
    else:
        return redirect(url_for('routes.login'))
