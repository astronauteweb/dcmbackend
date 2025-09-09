"""Add room system for service constraints

Revision ID: add_room_system
Revises: 
Create Date: 2025-09-04 12:43:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'add_room_system'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    # Create rooms table
    op.create_table('rooms',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(), nullable=False),
        sa.Column('room_type', sa.Enum('SPA_BATH_ROOM', 'MASSAGE_ROOM', name='roomtype'), nullable=False),
        sa.Column('capacity', sa.Integer(), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=True),
        sa.Column('description', sa.Text(), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_rooms_id'), 'rooms', ['id'], unique=False)
    
    # Add room_type_required to services table
    op.add_column('services', sa.Column('room_type_required', sa.Enum('SPA_BATH_ROOM', 'MASSAGE_ROOM', name='roomtype'), nullable=True))
    
    # Add room_id to bookings table
    op.add_column('bookings', sa.Column('room_id', sa.Integer(), nullable=True))
    op.create_foreign_key(None, 'bookings', 'rooms', ['room_id'], ['id'])
    
    # Insert default rooms
    op.execute("""
        INSERT INTO rooms (name, room_type, capacity, is_active, description) VALUES 
        ('Salle Aquatique', 'SPA_BATH_ROOM', 1, true, 'Salle dédiée au spa bébé et bain enveloppé'),
        ('Salle Massage', 'MASSAGE_ROOM', 1, true, 'Salle avec table de massage')
    """)
    
    # Update existing services with room requirements
    op.execute("""
        UPDATE services SET room_type_required = 'SPA_BATH_ROOM' 
        WHERE name IN ('Spa Bébé', 'Bain Enveloppé', 'Spa bébé', 'Bain enveloppé')
    """)
    
    op.execute("""
        UPDATE services SET room_type_required = 'MASSAGE_ROOM' 
        WHERE name LIKE '%Massage%' OR name LIKE '%massage%'
    """)


def downgrade():
    # Remove foreign key and column from bookings
    op.drop_constraint(None, 'bookings', type_='foreignkey')
    op.drop_column('bookings', 'room_id')
    
    # Remove room_type_required from services
    op.drop_column('services', 'room_type_required')
    
    # Drop rooms table
    op.drop_index(op.f('ix_rooms_id'), table_name='rooms')
    op.drop_table('rooms')
    
    # Drop enum type
    op.execute('DROP TYPE roomtype')
