-- Add administrator role to customers
IF COL_LENGTH('dbo.customer', 'isAdmin') IS NULL
BEGIN
    ALTER TABLE dbo.customer
    ADD isAdmin BIT NOT NULL DEFAULT (0);
END;

-- Assign test administrator
UPDATE dbo.customer
SET isAdmin = 1
WHERE userid = 'arnold';